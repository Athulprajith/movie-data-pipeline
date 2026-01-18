import pandas as pd
import requests
import re
import time
from datetime import datetime
from dotenv import load_dotenv
import os
import psycopg2
from io import StringIO

load_dotenv()

# -------------------------
# CONFIG
# -------------------------
DB_USER = os.getenv("DB_USER")
DB_PASSWORD = os.getenv("DB_PASSWORD")
DB_HOST = os.getenv("DB_HOST")
DB_PORT = os.getenv("DB_PORT")
DB_NAME = os.getenv("DB_NAME")

OMDB_API_KEY = os.getenv("OMDB_API_KEY")

MOVIES_CSV_PATH = "data/movies.csv"
RATINGS_CSV_PATH = "data/ratings.csv"

OMDB_LIMIT = 200  # only enrich first 200 movies


# -------------------------
# HELPERS
# -------------------------
def clean_title_and_year(raw_title: str):
    year_match = re.search(r"\((\d{4})\)$", raw_title.strip())
    year = int(year_match.group(1)) if year_match else None
    title = re.sub(r"\(\d{4}\)$", "", raw_title).strip()
    return title, year


def fetch_omdb_details(title: str, year: int | None):
    if not OMDB_API_KEY:
        return {"director": None, "plot": None, "imdb_rating": None, "box_office": None, "released_date": None}

    url = f"http://www.omdbapi.com/?t={title}&apikey={OMDB_API_KEY}"
    if year:
        url += f"&y={year}"

    try:
        r = requests.get(url, timeout=10)
        data = r.json()

        if data.get("Response") == "False":
            return {"director": None, "plot": None, "imdb_rating": None, "box_office": None, "released_date": None}

        imdb_rating = data.get("imdbRating")
        imdb_rating = None if imdb_rating in (None, "N/A") else float(imdb_rating)

        box_office = data.get("BoxOffice")
        if box_office and box_office != "N/A":
            box_office = int(box_office.replace("$", "").replace(",", ""))
        else:
            box_office = None

        released = data.get("Released")
        if released and released != "N/A":
            released_date = datetime.strptime(released, "%d %b %Y").date()
        else:
            released_date = None

        return {
            "director": None if data.get("Director") == "N/A" else data.get("Director"),
            "plot": None if data.get("Plot") == "N/A" else data.get("Plot"),
            "imdb_rating": imdb_rating,
            "box_office": box_office,
            "released_date": released_date,
        }

    except Exception:
        return {"director": None, "plot": None, "imdb_rating": None, "box_office": None, "released_date": None}


def get_pg_connection():
    return psycopg2.connect(
        host=DB_HOST,
        port=DB_PORT,
        dbname=DB_NAME,
        user=DB_USER,
        password=DB_PASSWORD
    )


def copy_dataframe(cur, df: pd.DataFrame, table: str, columns: list[str]):
    buffer = StringIO()
    df.to_csv(buffer, index=False, header=False, na_rep="")
    buffer.seek(0)

    col_str = ", ".join(columns)
    sql = f"COPY {table} ({col_str}) FROM STDIN WITH CSV"
    cur.copy_expert(sql, buffer)


# -------------------------
# ETL MAIN
# -------------------------
def main():
    print("✅ ETL started...")

    movies_df = pd.read_csv(MOVIES_CSV_PATH)
    ratings_df = pd.read_csv(RATINGS_CSV_PATH)

    print("Movies rows:", len(movies_df))
    print("Ratings rows:", len(ratings_df))

    # Prepare movies dataframe
    movies_df["clean_title"], movies_df["release_year"] = zip(*movies_df["title"].apply(clean_title_and_year))
    movies_load_df = movies_df[["movieId", "clean_title", "release_year"]].rename(columns={"movieId": "movie_id", "clean_title": "title"})

    movies_load_df["release_year"] = pd.to_numeric(movies_load_df["release_year"], errors="coerce")
    movies_load_df["release_year"] = movies_load_df["release_year"].astype("Int64")

    

    # Prepare genres mapping
    genre_rows = []
    mapping_rows = []

    for _, row in movies_df.iterrows():
        movie_id = int(row["movieId"])
        genres_raw = row["genres"]

        if isinstance(genres_raw, str) and genres_raw != "(no genres listed)":
            glist = genres_raw.split("|")
        else:
            glist = []

        for g in glist:
            g = g.strip()
            genre_rows.append(g)
            mapping_rows.append((movie_id, g))

    unique_genres_df = pd.DataFrame(sorted(set(genre_rows)), columns=["genre_name"])

    mapping_df = pd.DataFrame(mapping_rows, columns=["movie_id", "genre_name"])

    # Prepare ratings dataframe
    ratings_df["rating_timestamp"] = pd.to_datetime(ratings_df["timestamp"], unit="s")
    ratings_df = ratings_df.drop(columns=["timestamp"])
    ratings_df = ratings_df.rename(columns={"userId": "user_id", "movieId": "movie_id"})

    # -------------------------
    # LOAD USING COPY (FAST)
    # -------------------------
    conn = get_pg_connection()
    cur = conn.cursor()

    print("🧹 Clearing existing data...")
    cur.execute("TRUNCATE TABLE ratings, movie_genres, genres, movies RESTART IDENTITY CASCADE;")
    conn.commit()

    print("🚀 Loading movies using COPY...")
    copy_dataframe(cur, movies_load_df, "movies", ["movie_id", "title", "release_year"])
    conn.commit()

    print("🚀 Loading genres using COPY...")
    copy_dataframe(cur, unique_genres_df, "genres", ["genre_name"])
    conn.commit()

    # ✅ Proper bulk insert mapping using executemany
    cur.execute("DELETE FROM movie_genres;")
    conn.commit()

    cur.execute("CREATE TEMP TABLE tmp_map(movie_id INT, genre_name TEXT);")
    conn.commit()

    buffer = StringIO()
    mapping_df.to_csv(buffer, index=False, header=False)
    buffer.seek(0)
    cur.copy_expert("COPY tmp_map (movie_id, genre_name) FROM STDIN WITH CSV", buffer)
    conn.commit()

    cur.execute("""
        INSERT INTO movie_genres (movie_id, genre_id)
        SELECT tm.movie_id, g.genre_id
        FROM tmp_map tm
        JOIN genres g ON g.genre_name = tm.genre_name
        ON CONFLICT DO NOTHING;
    """)
    conn.commit()

    print("🚀 Loading ratings using COPY (FAST)...")
    copy_dataframe(cur, ratings_df[["user_id", "movie_id", "rating", "rating_timestamp"]],
                   "ratings",
                   ["user_id", "movie_id", "rating", "rating_timestamp"])
    conn.commit()

    # -------------------------
    # OMDb enrichment (only first OMDB_LIMIT movies)
    # -------------------------
    print(f"🎯 Enriching first {OMDB_LIMIT} movies from OMDb...")
    sample_movies = movies_load_df.head(OMDB_LIMIT)

    for idx, row in sample_movies.iterrows():
        movie_id = int(row["movie_id"])
        title = row["title"]
        year = int(row["release_year"]) if pd.notna(row["release_year"]) else None

        omdb = fetch_omdb_details(title, year)

        cur.execute("""
            UPDATE movies
            SET director = %s,
                plot = %s,
                imdb_rating = %s,
                box_office = %s,
                released_date = %s
            WHERE movie_id = %s;
        """, (omdb["director"], omdb["plot"], omdb["imdb_rating"], omdb["box_office"], omdb["released_date"], movie_id))

        if idx % 20 == 0:
            conn.commit()
            time.sleep(0.2)

    conn.commit()
    cur.close()
    conn.close()

    print("✅ ETL completed successfully!")


if __name__ == "__main__":
    main()

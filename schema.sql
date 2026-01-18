DROP TABLE IF EXISTS ratings CASCADE;
DROP TABLE IF EXISTS movie_genres CASCADE;
DROP TABLE IF EXISTS genres CASCADE;
DROP TABLE IF EXISTS movies CASCADE;



CREATE TABLE movies (movie_id  INTEGER PRIMARY KEY,title  TEXT NOT NULL, release_year   INTEGER,director       TEXT,plot           TEXT,imdb_rating    NUMERIC(3,1), box_office     BIGINT,released_date  DATE, created_at     TIMESTAMP DEFAULT NOW());


CREATE TABLE genres ( genre_id    SERIAL PRIMARY KEY,genre_name  TEXT UNIQUE NOT NULL);


CREATE TABLE movie_genres (movie_id  INTEGER NOT NULL, genre_id  INTEGER NOT NULL, PRIMARY KEY (movie_id, genre_id), FOREIGN KEY (movie_id) REFERENCES movies(movie_id) ON DELETE CASCADE, FOREIGN KEY (genre_id) REFERENCES genres(genre_id) ON DELETE CASCADE);


CREATE TABLE ratings ( rating_id        SERIAL PRIMARY KEY, user_id          INTEGER NOT NULL, movie_id         INTEGER NOT NULL, rating           NUMERIC(2,1) NOT NULL,rating_timestamp TIMESTAMP, FOREIGN KEY (movie_id) REFERENCES movies(movie_id) ON DELETE CASCADE );

CREATE INDEX idx_ratings_movie_id ON ratings(movie_id);


CREATE INDEX idx_ratings_user_id ON ratings(user_id);


CREATE INDEX idx_movies_release_year ON movies(release_year);
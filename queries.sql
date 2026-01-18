-- 1) Which movie has the highest average rating?
SELECT
    m.title,
    ROUND(AVG(r.rating), 2) AS avg_rating,
    COUNT(r.rating) AS rating_count
FROM movies m
JOIN ratings r ON m.movie_id = r.movie_id
GROUP BY m.movie_id, m.title
ORDER BY avg_rating DESC, rating_count DESC
LIMIT 1;


-- 2) Top 5 movie genres with highest average rating
SELECT
    g.genre_name,
    ROUND(AVG(r.rating), 2) AS avg_rating,
    COUNT(r.rating) AS rating_count
FROM genres g
JOIN movie_genres mg ON g.genre_id = mg.genre_id
JOIN ratings r ON mg.movie_id = r.movie_id
GROUP BY g.genre_name
ORDER BY avg_rating DESC, rating_count DESC
LIMIT 5;


-- 3) Director with most movies in dataset
-- Note: Director exists only for movies enriched using OMDb
SELECT
    director,
    COUNT(*) AS movie_count
FROM movies
WHERE director IS NOT NULL AND director <> ''
GROUP BY director
ORDER BY movie_count DESC
LIMIT 1;


-- 4) Average rating of movies released each year
SELECT
    m.release_year,
    ROUND(AVG(r.rating), 2) AS avg_rating,
    COUNT(r.rating) AS rating_count
FROM movies m
JOIN ratings r ON m.movie_id = r.movie_id
WHERE m.release_year IS NOT NULL
GROUP BY m.release_year
ORDER BY m.release_year;

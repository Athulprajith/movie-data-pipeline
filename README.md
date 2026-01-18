# Movie Data Pipeline (MovieLens + OMDb)

## Overview
This project builds a simple ETL pipeline that:
1. Extracts movie and rating data from the MovieLens "latest small" dataset (`movies.csv`, `ratings.csv`)
2. Enriches movie data using the OMDb API (Director, Plot, IMDb rating, BoxOffice, Released date)
3. Loads the cleaned and structured data into a PostgreSQL database
4. Answers analytical questions using SQL

## Tech Stack
- Python 3
- PostgreSQL
- pandas
- SQLAlchemy
- psycopg2
- requests
- python-dotenv

## Project Structure

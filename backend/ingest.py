import os
import time
import requests
from neo4j import GraphDatabase
from dotenv import load_dotenv

load_dotenv()

NEO4J_URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
NEO4J_USERNAME = os.getenv("NEO4J_USERNAME", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "password")
TMDB_BEARER_TOKEN = os.getenv("TMDB_BEARER_TOKEN", "")

HEADERS = {
    "accept": "application/json",
    "Authorization": f"Bearer {TMDB_BEARER_TOKEN}"
}

# Number of TMDB pages to pull (20 movies per page)
PAGES_TO_FETCH = 50

class TMDbGraphIngestor:
    def __init__(self, uri, user, password):
        self.driver = GraphDatabase.driver(uri, auth=(user, password))

    def close(self):
        self.driver.close()

    def create_constraints(self):
        with self.driver.session() as session:
            print("Creating graph constraints...")
            # For TMDB we use standard IDs
            session.run("CREATE CONSTRAINT IF NOT EXISTS FOR (m:Movie) REQUIRE m.id IS UNIQUE")
            session.run("CREATE CONSTRAINT IF NOT EXISTS FOR (g:Genre) REQUIRE g.id IS UNIQUE")
            session.run("CREATE CONSTRAINT IF NOT EXISTS FOR (p:Person) REQUIRE p.id IS UNIQUE")

    def ingest_genres(self, genres):
        query = """
        UNWIND $rows AS row
        MERGE (g:Genre {id: row.id})
        SET g.name = row.name
        """
        with self.driver.session() as session:
            session.run(query, rows=genres)
            print(f"Ingested {len(genres)} genres.")

    def ingest_movies_batch(self, movies_batch):
        # We also need to build Movie -> Genre edges
        query = """
        UNWIND $rows AS row
        MERGE (m:Movie {id: row.id})
        SET m.title = row.title,
            m.overview = row.overview,
            m.release_date = row.release_date,
            m.vote_average = row.vote_average,
            m.popularity = row.popularity
        WITH m, row
        UNWIND row.genre_ids AS genreId
        MATCH (g:Genre {id: genreId})
        MERGE (m)-[:IN_GENRE]->(g)
        """
        with self.driver.session() as session:
            session.run(query, rows=movies_batch)

    def ingest_cast_crew(self, credits_batch):
        cast_query = """
        UNWIND $rows AS row
        MATCH (m:Movie {id: row.movie_id})
        UNWIND row.cast AS actor
        MERGE (p:Person {id: actor.id})
        SET p.name = actor.name
        MERGE (p)-[r:ACTED_IN]->(m)
        SET r.character = actor.character
        """
        
        crew_query = """
        UNWIND $rows AS row
        MATCH (m:Movie {id: row.movie_id})
        UNWIND row.crew AS crew_member
        MERGE (d:Person {id: crew_member.id})
        SET d.name = crew_member.name
        MERGE (d)-[:DIRECTED]->(m)
        """
        with self.driver.session() as session:
            session.run(cast_query, rows=credits_batch)
            session.run(crew_query, rows=credits_batch)


def fetch_genres():
    url = "https://api.themoviedb.org/3/genre/movie/list"
    res = requests.get(url, headers=HEADERS)
    res.raise_for_status()
    return res.json().get("genres", [])

def fetch_popular_movies(pages=5):
    movies = []
    url = "https://api.themoviedb.org/3/movie/popular"
    for page in range(1, pages + 1):
        print(f"Fetching popular movies page {page}/{pages}...")
        res = requests.get(f"{url}?page={page}", headers=HEADERS)
        if res.status_code == 200:
            movies.extend(res.json().get("results", []))
        else:
            print(f"Error fetching page {page}: {res.status_code}")
        time.sleep(0.1) # TMDB Rate Limit buffer
    return movies

def fetch_movie_credits(movie_id):
    url = f"https://api.themoviedb.org/3/movie/{movie_id}/credits"
    res = requests.get(url, headers=HEADERS)
    if res.status_code == 200:
        data = res.json()
        cast = data.get("cast", [])[:5] # Top 5 cast members
        crew = [c for c in data.get("crew", []) if c.get("job") == "Director"]
        return {"movie_id": movie_id, "cast": cast, "crew": crew}
    return None

def main():
    if not TMDB_BEARER_TOKEN or TMDB_BEARER_TOKEN == "your_tmdb_v4_bearer_token_here":
        print("ERROR: TMDB_BEARER_TOKEN is not set in .env file.")
        return

    print("Connecting to Neo4j...")
    ingestor = TMDbGraphIngestor(NEO4J_URI, NEO4J_USERNAME, NEO4J_PASSWORD)
    ingestor.create_constraints()

    print("Fetching Genres from TMDB...")
    genres = fetch_genres()
    ingestor.ingest_genres(genres)

    print(f"Fetching top {PAGES_TO_FETCH * 20} popular movies...")
    movies = fetch_popular_movies(PAGES_TO_FETCH)
    
    print("Ingesting movies into Graph Database...")
    ingestor.ingest_movies_batch(movies)

    print("Fetching Cast and Crews...")
    credits_batch = []
    for idx, movie in enumerate(movies):
        if idx > 0 and idx % 50 == 0:
            print(f"Ingested {idx} movies cast & crew...")
            ingestor.ingest_cast_crew(credits_batch)
            credits_batch = []
            
        credits = fetch_movie_credits(movie["id"])
        if credits:
            credits_batch.append(credits)
        time.sleep(0.05) # Buffer
        
    if credits_batch:
        ingestor.ingest_cast_crew(credits_batch)

    ingestor.close()
    print("TMDB Graph ingestion completed successfully! Now you have movies, actors, and directors.")

if __name__ == "__main__":
    start = time.time()
    main()
    print(f"Total time elapsed: {time.time() - start:.2f} seconds")

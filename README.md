# 🎬 Movie Recommendation GraphRAG

A Graph Retrieval-Augmented Generation (GraphRAG) application for intelligent movie recommendations. It builds a Neo4j knowledge graph using The Movie Database (TMDB) API and leverages Large Language Models (LLMs) to translate natural language queries into Cypher statements, allowing you to reason over movies, genres, actors, and directors.

## Features
- **Knowledge Graph Ingestion**: Automatically fetches popular movies, genres, cast, and directors from TMDB and constructs a Neo4j graph network.
- **Natural Language Querying**: Chat naturally to ask complex graph questions (e.g., *"What characters did Leonardo DiCaprio play in sci-fi movies?"*).
- **Multi-LLM Support**: Built with LangChain, seamlessly supporting Groq (Llama 3), OpenAI (GPT), and OpenRouter models.
- **FastAPI Backend**: A robust REST API serving the GraphRAG chat capabilities.
- **Streamlit Frontend**: An interactive, user-friendly chat UI for asking questions and discovering recommendations.
- **Docker Integration**: Spin up the Neo4j Graph Database effortlessly using Docker Compose.

## Project Structure
```text
MovieRecommendationGRAG/
├── backend/
│   ├── ingest.py       # TMDB API ingestion script for populating the Neo4j graph
│   └── main.py         # FastAPI application with LangChain GraphCypherQAChain integration
├── frontend/
│   └── app.py          # Streamlit chat interface
├── neo4j/              # Docker volumes for Neo4j data & logs
├── docker-compose.yml  # Docker Compose for the Neo4j Database
├── requirements.txt    # Python dependencies
└── .env                # Environment variables configuration
```

## Setup & Run Instructions

### 1. Prerequisites
- [Docker](https://www.docker.com/) & Docker Compose
- Python 3.8+
- [TMDB API Token](https://developer.themoviedb.org/reference/intro/authentication) (v4 Bearer Token)
- LLM API Key ([Groq](https://console.groq.com/keys), [OpenAI](https://platform.openai.com/api-keys), or [OpenRouter](https://openrouter.ai/keys))

### 2. Configure Environment Variables
Make sure your `.env` file in the root directory contains your API keys:
```env
NEO4J_URI=bolt://localhost:7687
NEO4J_USERNAME=neo4j
NEO4J_PASSWORD=password

# Add your preferred LLM Keys
GROQ_API_KEY=your_groq_api_key_here
OPENAI_API_KEY=your_openai_api_key_here
OPENROUTER_API_KEY=your_openrouter_api_key_here

# Required for data ingestion
TMDB_BEARER_TOKEN=your_tmdb_v4_bearer_token_here
```

### 3. Start the Neo4j Database
Initialize the graph database environment via Docker:
```bash
docker-compose up -d
```
Access the Neo4j Browser at `http://localhost:7474` (Default login is `neo4j` / `password`).

### 4. Install Dependencies
Create a virtual environment and install the required Python packages:
```bash
python -m venv venv
# Ensure you activate the virtual environment:
# Windows: venv\Scripts\activate
# Unix: source venv/bin/activate

pip install -r requirements.txt
```

### 5. Ingest Graph Data
Populate your Neo4j database with TMDB data (movies, cast, crew, and genres):
```bash
python backend/ingest.py
```
*(Wait until it fetches and pushes all the nodes and relationships into Neo4j)*

### 6. Run the Backend API
Start the FastAPI server:
```bash
python backend/main.py
```
*The API will be available at `http://localhost:8000`.*

### 7. Run the Frontend UI
Open a **new terminal**, activate the virtual environment, and run:
```bash
streamlit run frontend/app.py
```
*The Streamlit web interface will open at `http://localhost:8501`.*

## Example Queries to Try
Once the app is running, try asking:
- *"What are the most popular Action movies?"*
- *"Which movies were directed by Christopher Nolan?"*
- *"What characters did Leonardo DiCaprio play in sci-fi movies?"*
- *"Show me movies with a vote average higher than 8.0."*

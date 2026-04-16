import os
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from dotenv import load_dotenv
from langchain_neo4j import Neo4jGraph, GraphCypherQAChain
from langchain_groq import ChatGroq
from langchain_openai import ChatOpenAI

load_dotenv()

app = FastAPI(title="Movie GraphRAG API")

# Neo4j configuration
NEO4J_URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
NEO4J_USERNAME = os.getenv("NEO4J_USERNAME", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "password")

# API Keys
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")

try:
    graph = Neo4jGraph(
        url=NEO4J_URI,
        username=NEO4J_USERNAME,
        password=NEO4J_PASSWORD,
    )
except Exception as e:
    print(f"Warning: Could not connect to Neo4j on startup. {e}")
    graph = None

class ChatRequest(BaseModel):
    query: str
    llm_provider: str = "Groq"

def get_llm(provider: str):
    provider = provider.lower()
    if provider == "groq":
        if not GROQ_API_KEY or GROQ_API_KEY == "your_groq_api_key_here":
            raise ValueError("GROQ_API_KEY is not set.")
        return ChatGroq(groq_api_key=GROQ_API_KEY, model_name="llama-3.3-70b-versatile")
    elif provider == "openai":
        if not OPENAI_API_KEY or OPENAI_API_KEY == "your_openai_api_key_here":
            raise ValueError("OPENAI_API_KEY is not set.")
        return ChatOpenAI(api_key=OPENAI_API_KEY, model="gpt-3.5-turbo")
    elif provider == "openrouter":
        if not OPENROUTER_API_KEY or OPENROUTER_API_KEY == "your_openrouter_api_key_here":
            raise ValueError("OPENROUTER_API_KEY is not set.")
        return ChatOpenAI(
            api_key=OPENROUTER_API_KEY,
            base_url="https://openrouter.ai/api/v1",
            model="openai/gpt-3.5-turbo"
        )
    else:
        raise ValueError(f"Unknown LLM provider: {provider}")


@app.post("/chat")
async def chat_endpoint(request: ChatRequest):
    if graph is None:
        raise HTTPException(status_code=503, detail="Neo4j graph database is not connected.")
        
    try:
        llm = get_llm(request.llm_provider)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

    try:
        from langchain_core.prompts import PromptTemplate
        
        # Define a custom Cypher generation prompt to guide the LLM's syntax
        cypher_template = """Task: Generate Cypher statement to query a graph database.
Instructions:
Use only the provided relationship types and properties in the schema.
Do not use any other relationship types or properties that are not provided.
Ensure your Cypher query is STRICTLY compatible with Neo4j 5.x syntax:
1. Do NOT use invalid variable-length path syntax like `*(..)`. Use `*..` instead (e.g., `-[*1..3]->`).
2. Do NOT use pattern expressions in COUNT or size like `COUNT((n)-[:R]->())` or `size((n)-[:R]->())`. Instead, use COUNT subqueries: `COUNT {{ (n)-[:R]->() }}`.
3. To access properties of a relationship, you MUST assign it a variable first. Do NOT use `node.RELATIONSHIP.property`. Use `-[r:RELATIONSHIP]->` and then access `r.property`.
4. When asked for "popular" or "most popular" movies, ALWAYS use `ORDER BY node.popularity DESC`.
5. When asked for "best" or "top rated" movies, ALWAYS use `ORDER BY node.vote_average DESC`.
Schema:
{schema}
Note: Do not include any explanations or apologies in your responses.
Do not respond to any questions that might ask anything else than for you to construct a Cypher statement.
Do not include any text except the generated Cypher statement.
Question: {question}"""
        
        cypher_prompt = PromptTemplate(
            template=cypher_template,
            input_variables=["schema", "question"]
        )
        
        chain = GraphCypherQAChain.from_llm(
            graph=graph,
            cypher_llm=llm,
            qa_llm=llm,
            cypher_prompt=cypher_prompt,
            verbose=True,
            validate_cypher=True,
            allow_dangerous_requests=True
        )
        response = chain.invoke({"query": request.query})
        return {"response": response["result"]}
    except Exception as e:
        print("Error processing query:", e)
        raise HTTPException(status_code=500, detail=f"An error occurred while processing the query: {e}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

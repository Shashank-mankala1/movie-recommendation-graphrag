import streamlit as st
import requests

# FastAPI Backend URL
API_URL = "http://localhost:8000/chat"

st.set_page_config(page_title="Movie GraphRAG", page_icon="🎬", layout="wide")

st.title("🎬 Movie Recommendation GraphRAG")
st.markdown("Ask natural language questions about movies, genres, ratings, and tags. The AI translates your questions to graph database queries to find the best recommendations!")

# Sidebar for configuration
with st.sidebar:
    st.header("⚙️ Configuration")
    llm_provider = st.selectbox(
        "Select LLM Provider",
        ("Groq", "OpenAI", "OpenRouter"),
        index=0,
        help="Choose the underlying LLM to power the GraphRAG reasoning. Note: API keys must be set in the .env file."
    )
    
    st.markdown("---")
    st.markdown("""
    ### Example Queries:
    - *What are the most popular Action movies?*
    - *Which movies were directed by Christopher Nolan after 2010?*
    - *What characters did Leonardo DiCaprio play in sci-fi movies?*
    """)
    st.markdown("---")
    if st.button("Clear Chat"):
        st.session_state.messages = []

# Initialize chat history
if "messages" not in st.session_state:
    st.session_state.messages = []

# Display chat messages from history on app rerun
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# React to user input
if prompt := st.chat_input("Ask about movies..."):
    # Display user message in chat message container
    st.chat_message("user").markdown(prompt)
    
    # Add user message to chat history
    st.session_state.messages.append({"role": "user", "content": prompt})

    with st.chat_message("assistant"):
        with st.spinner("Analyzing graph database..."):
            try:
                response = requests.post(
                    API_URL,
                    json={
                        "query": prompt,
                        "llm_provider": llm_provider
                    }
                )
                
                if response.status_code == 200:
                    answer = response.json().get("response", "No response received.")
                else:
                    answer = f"Error from backend: {response.status_code} - {response.text}"
            except Exception as e:
                answer = f"Error connecting to backend: {e}"
        
        st.markdown(answer)
    
    # Add assistant message to chat history
    st.session_state.messages.append({"role": "assistant", "content": answer})

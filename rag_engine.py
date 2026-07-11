import os
from dotenv import load_dotenv
load_dotenv()

import numpy as np
from google import genai
from google.genai import types

try:
    import faiss
    FAISS_AVAILABLE = True
except ImportError:
    FAISS_AVAILABLE = False

# Initialize Gemini client using API key from .env
_api_key = os.getenv("GEMINI_API_KEY")
try:
    client = genai.Client(api_key=_api_key)
    print("Gemini Client initialized successfully.")
except Exception as e:
    print(f"Warning: Could not initialize Gemini Client: {e}")
    client = None


def chunk_text(text: str, chunk_size: int = 2000, overlap: int = 200) -> list[str]:
    """Split text into overlapping chunks for context windows."""
    if not text:
        return []
    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunks.append(text[start:end])
        start += chunk_size - overlap
    return chunks


async def build_faiss_index(text: str) -> tuple[object, list[str]]:
    """
    Build a simple index from text chunks.
    We skip heavy embedding for now and use keyword-based retrieval
    which works reliably without requiring specific embedding model access.
    """
    chunks = chunk_text(text)
    if not chunks:
        chunks = ["No information available."]
    # Return chunks with a simple list-based index (no FAISS needed)
    return list(range(len(chunks))), chunks


async def retrieve_context(index, chunks: list[str], query: str, top_k: int = 5) -> str:
    """
    Simple keyword-based context retrieval.
    Scores each chunk by counting how many query words appear in it.
    This is fast and works without any embedding API calls.
    """
    query_words = set(query.lower().split())
    
    scored = []
    for i, chunk in enumerate(chunks):
        chunk_lower = chunk.lower()
        score = sum(1 for word in query_words if word in chunk_lower)
        scored.append((score, i, chunk))
    
    # Sort by score descending, take top_k
    scored.sort(key=lambda x: x[0], reverse=True)
    top_chunks = [chunk for _, _, chunk in scored[:top_k]]
    
    return "\n\n---\n\n".join(top_chunks)


async def generate_answer(context: str, query: str) -> str:
    """Generate a contextual answer using Gemini generative model."""
    if not client:
        return "Error: AI service is not configured. Please check GEMINI_API_KEY in the .env file."

    prompt = (
        "You are a helpful business assistant. Use ONLY the following website information to answer the user's question. "
        "If the answer is not in the context, say you don't have that information but offer to help with what you know.\n\n"
        f"WEBSITE CONTEXT:\n{context}\n\n"
        f"USER QUESTION: {query}\n\n"
        "ANSWER:"
    )

    try:
        response = await client.aio.models.generate_content(
            model='models/gemini-2.5-flash',
            contents=prompt
        )
        return response.text
    except Exception as e:
        print(f"Gemini generate_content error: {e}")
        return f"Sorry, I encountered an error generating a response. Please try again."

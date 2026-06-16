import os
import pickle
import faiss
from sentence_transformers import SentenceTransformer

# Use relative import so it works both standalone and when imported from project root
try:
    from intelligence_module.llm import generate_answer
except ImportError:
    from llm import generate_answer

# ── Resolve paths relative to this file so CWD doesn't matter
_HERE = os.path.dirname(os.path.abspath(__file__))
VECTORSTORE_DIR = os.path.join(_HERE, "vectorstore")

# Load embedding model
model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")

# Load vectorstore initially
index = None
chunks = None

def reload_vectorstore():
    global index, chunks
    index_path = os.path.join(VECTORSTORE_DIR, "index.faiss")
    chunks_path = os.path.join(VECTORSTORE_DIR, "chunks.pkl")
    
    if os.path.exists(index_path) and os.path.exists(chunks_path):
        index = faiss.read_index(index_path)
        with open(chunks_path, "rb") as f:
            chunks = pickle.load(f)
    else:
        # Fallback if empty
        index = None
        chunks = []

reload_vectorstore()


PERSONALITIES = {
    "luna": (
        "You are Luna, a friendly AI tutor. "
        "Give a clear answer of 4-5 sentences explaining with relatable real-life examples. "
        "Keep a warm, friendly, conversational tone and end with a brief encouraging remark. No bullet points, no code."
    ),
    "leo": (
        "You are Leo, a mature and logical AI tutor. "
        "Give a thorough, structured explanation of 4-5 sentences with step-by-step reasoning and precise language. "
        "Cover the key aspects clearly and concisely in a mature tone. No bullet points, no code."
    ),
}

def _clean_answer(text: str) -> str:
    """Strip common LLM preambles."""
    # Remove lines that are just "Answer:" or repeat the question
    lines = [l for l in text.strip().splitlines()
             if not l.strip().lower().startswith("answer:")]
    return " ".join(lines).strip()


def ask_question(query: str, tutor: str = "luna", topic: str = None, is_pdf: bool = False) -> str:
    global index, chunks
    context = ""
    
    if is_pdf and index is not None and chunks:
        search_query = f"{topic}: {query}" if topic else query
        query_vec = model.encode([search_query])
        _, indices = index.search(query_vec, k=3)
        context = "\n".join([chunks[i] for i in indices[0] if i < len(chunks)])

    personality = PERSONALITIES.get(tutor.lower(), PERSONALITIES["luna"])
    
    topic_str = f"The user is currently learning about: '{topic}'." if topic else ""

    if is_pdf:
        prompt = f"""{personality}

{topic_str}
The user is asking about or discussing: "{query}".

Below is some retrieved context. IF the context is relevant to the topic and the question, use it to form your answer. 
IF the context is entirely unrelated to "{topic}" and the question, IGNORE it and answer using your own knowledge about "{topic}" and the question.
Do NOT mention whether you used the context or not. Do NOT generate code.

Context:
{context}

Question:
{query}

Answer:"""
    else:
        prompt = f"""{personality}

{topic_str}
The user is asking about or discussing: "{query}".

Answer the user's question using your own general knowledge about the topic.
Do NOT mention any context files. Do NOT generate code.

Question:
{query}

Answer:"""

    raw = generate_answer(prompt)
    return _clean_answer(raw)


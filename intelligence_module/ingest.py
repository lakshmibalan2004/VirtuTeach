import os
import pickle
from sentence_transformers import SentenceTransformer
import faiss
from pdf_loader import load_pdf_text

_HERE = os.path.dirname(os.path.abspath(__file__))
VECTOR_DIR = os.path.join(_HERE, "vectorstore")
DATA_DIR = os.path.join(_HERE, "data")

def ingest_all_pdfs():
    os.makedirs(VECTOR_DIR, exist_ok=True)

    all_text = ""

    # 🔥 Load ALL PDFs from data folder
    for file in os.listdir(DATA_DIR):
        if file.endswith(".pdf"):
            pdf_path = os.path.join(DATA_DIR, file)
            print(f"📄 Loading {file}")
            text = load_pdf_text(pdf_path)
            all_text += text + "\n"

    if not all_text.strip():
        raise ValueError("❌ No text found in PDFs")

    # Chunk text
    chunks = [all_text[i:i+500] for i in range(0, len(all_text), 500)]

    print(f"🔹 Total chunks created: {len(chunks)}")

    # Embeddings
    model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")
    embeddings = model.encode(chunks)

    # FAISS index
    dimension = embeddings.shape[1]
    index = faiss.IndexFlatL2(dimension)
    index.add(embeddings)

    # Save
    faiss.write_index(index, f"{VECTOR_DIR}/index.faiss")

    with open(f"{VECTOR_DIR}/chunks.pkl", "wb") as f:
        pickle.dump(chunks, f)

    print("✅ Multi-PDF Vectorstore created successfully!")

def ingest_single_pdf(pdf_path: str):
    """Ingest a single uploaded PDF and append it to the existing vector store."""
    os.makedirs(VECTOR_DIR, exist_ok=True)
    
    print(f"📄 Loading {pdf_path}")
    text = load_pdf_text(pdf_path)
    
    if not text.strip():
        raise ValueError("❌ No text found in PDF")
        
    chunks = [text[i:i+500] for i in range(0, len(text), 500)]
    print(f"🔹 Total chunks created for PDF: {len(chunks)}")
    
    model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")
    embeddings = model.encode(chunks)
    
    index_path = os.path.join(VECTOR_DIR, "index.faiss")
    chunks_path = os.path.join(VECTOR_DIR, "chunks.pkl")
    
    index_path = os.path.join(VECTOR_DIR, "index.faiss")
    chunks_path = os.path.join(VECTOR_DIR, "chunks.pkl")
    
    # Create new (replace existing)
    dimension = embeddings.shape[1]
    index = faiss.IndexFlatL2(dimension)
    index.add(embeddings)
    chunks_to_save = chunks
        
    faiss.write_index(index, index_path)
    with open(chunks_path, "wb") as f:
        pickle.dump(chunks_to_save, f)
        
    print("✅ PDF Vectorstore ALONE saved successfully!")

if __name__ == "__main__":
    ingest_all_pdfs()
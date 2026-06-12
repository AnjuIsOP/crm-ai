import chromadb
from chromadb.utils import embedding_functions
from pathlib import Path

# Use local embeddings - no API key needed, runs on your machine
embedding_fn = embedding_functions.DefaultEmbeddingFunction()

# Setup ChromaDB
chroma_client = chromadb.PersistentClient(path="../chroma_db")

collection = chroma_client.get_or_create_collection(
    name="knowledge_base",
    embedding_function=embedding_fn
)

def chunk_text(text, chunk_size=400, overlap=50):
    """Split text into overlapping chunks"""
    words = text.split()
    chunks = []
    i = 0
    while i < len(words):
        chunk = " ".join(words[i:i+chunk_size])
        chunks.append(chunk)
        i += chunk_size - overlap
    return chunks

def seed_knowledge_base():
    """Load all markdown files into ChromaDB"""
    kb_path = Path("../knowledge_base")
    docs_added = 0

    for md_file in kb_path.glob("*.md"):
        print(f"Loading {md_file.name}...")
        text = md_file.read_text(encoding="utf-8")
        chunks = chunk_text(text)

        for i, chunk in enumerate(chunks):
            doc_id = f"{md_file.stem}_{i}"

            existing = collection.get(ids=[doc_id])
            if existing["ids"]:
                continue

            collection.add(
                documents=[chunk],
                ids=[doc_id],
                metadatas=[{"source": md_file.stem, "chunk": i}]
            )
            docs_added += 1

    print(f"✓ Knowledge base seeded: {docs_added} chunks added")
    return docs_added

def search_knowledge_base(query, n_results=3):
    """Search for relevant policy chunks"""
    results = collection.query(
        query_texts=[query],
        n_results=n_results
    )

    chunks = []
    for i, doc in enumerate(results["documents"][0]):
        chunks.append({
            "text": doc,
            "source": results["metadatas"][0][i]["source"],
            "score": round(1 - results["distances"][0][i], 3)
        })

    return chunks

if __name__ == "__main__":
    seed_knowledge_base()

    print("\n--- Test: refund policy ---")
    results = search_knowledge_base("refund policy for angry customer")
    for r in results:
        print(f"Source: {r['source']} | Score: {r['score']}")
        print(f"Text: {r['text'][:200]}...")
        print()

    print("\n--- Test: GDPR request ---")
    results = search_knowledge_base("GDPR data portability request")
    for r in results:
        print(f"Source: {r['source']} | Score: {r['score']}")
        print(f"Text: {r['text'][:200]}...")
        print()
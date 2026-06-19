# retrieval/indexer.py
import sys, os, sqlite3
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from retrieval.chroma_client import ChromaClient
from retrieval.embeddings import Embedder
from config_loader import load_config

def index_all():
    config   = load_config()
    db_path  = config["database"]["path"]
    embedder = Embedder(config["chroma"]["embedding_model"])
    chroma   = ChromaClient(
        config["chroma"]["persist_directory"],
        config["chroma"]["collection_name"],
        embedder
    )

    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row

    # FAQs
    rows = conn.execute("SELECT * FROM faqs").fetchall()
    if rows:
        docs  = [f"Q: {r['question']} A: {r['answer']}" for r in rows]
        metas = [{"source": "faq", "id": str(r["id"])} for r in rows]
        ids   = [f"faq_{r['id']}" for r in rows]
        chroma.delete_ids(ids)
        chroma.add_documents(docs, metas, ids)
        print(f"  FAQs indexed: {len(docs)}")

    # Products
    rows = conn.execute("SELECT * FROM products").fetchall()
    if rows:
        docs  = [f"{r['name']} - {r['category']} - price: {r['price']} rupees - {r['description']}" for r in rows]
        metas = [{"source": "product", "id": str(r["id"])} for r in rows]
        ids   = [f"prod_{r['id']}" for r in rows]
        chroma.delete_ids(ids)
        chroma.add_documents(docs, metas, ids)
        print(f"  Products indexed: {len(docs)}")

    # Contacts
    rows = conn.execute("SELECT * FROM contacts").fetchall()
    if rows:
        docs  = [f"{r['name']} - {r['role']} - phone: {r['phone']} - email: {r['email']}" for r in rows]
        metas = [{"source": "contact", "id": str(r["id"])} for r in rows]
        ids   = [f"contact_{r['id']}" for r in rows]
        chroma.delete_ids(ids)
        chroma.add_documents(docs, metas, ids)
        print(f"  Contacts indexed: {len(docs)}")

    conn.close()
    print(f"\nTotal in ChromaDB: {chroma.count()} documents")
    print("Indexing complete!")

if __name__ == "__main__":
    index_all()
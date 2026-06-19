# retrieval/chroma_client.py
import chromadb
from chromadb import Settings
from retrieval.embeddings import Embedder

class ChromaClient:
    def __init__(self, persist_dir: str, collection_name: str, embedder: Embedder):
        self.embedder = embedder
        self.client   = chromadb.PersistentClient(
            path=persist_dir,
            settings=Settings(anonymized_telemetry=False)
        )
        # Auto-fix: agar wrong space hai to rebuild
        try:
            col  = self.client.get_collection(collection_name)
            meta = col.metadata or {}
            if meta.get("hnsw:space") != "cosine":
                self.client.delete_collection(collection_name)
                raise Exception("rebuild")
            self.collection = col
        except Exception:
            self.collection = self.client.create_collection(
                name=collection_name,
                metadata={"hnsw:space": "cosine"}
            )

    def add_documents(self, documents, metadatas=None, ids=None):
        if ids is None:
            ids = [str(i) for i in range(len(documents))]
        embeddings = self.embedder.embed(documents)
        self.collection.add(
            documents=documents, embeddings=embeddings,
            metadatas=metadatas, ids=ids
        )

    def query(self, query_text: str, n_results: int = 5) -> dict:
        qemb = self.embedder.embed_one(query_text)
        return self.collection.query(
            query_embeddings=[qemb],
            n_results=min(n_results, self.collection.count()),
            include=["documents", "metadatas", "distances"]
        )

    def delete_ids(self, ids: list):
        try:
            self.collection.delete(ids=ids)
        except Exception:
            pass

    def count(self) -> int:
        return self.collection.count()
import chromadb
from chromadb.utils import embedding_functions
import os

# Initialize persistent ChromaDB client
DB_PATH = os.path.join(os.path.dirname(__file__), "chroma_db")
_client = None
_emb_fn = None
_collections = {}

def get_client():
    global _client
    if _client is None:
        _client = chromadb.PersistentClient(path=DB_PATH)
    return _client

def get_emb_fn():
    global _emb_fn
    if _emb_fn is None:
        # Use sentence-transformers for local embeddings
        _emb_fn = embedding_functions.SentenceTransformerEmbeddingFunction(model_name="all-MiniLM-L6-v2")
    return _emb_fn

def get_collection(name: str):
    global _collections
    if name not in _collections:
        client = get_client()
        emb_fn = get_emb_fn()
        _collections[name] = client.get_or_create_collection(
            name=name, 
            embedding_function=emb_fn,
            metadata={"hnsw:space": "cosine"}
        )
    return _collections[name]

class HybridRecommender:
    def __init__(self):
        self.profile_coll_name = "user_profiles"

    def get_profile_embedding(self, profile_id: str):
        coll = get_collection(self.profile_coll_name)
        results = coll.get(ids=[profile_id], include=["embeddings"])
        if results and results.get("embeddings") is not None and len(results["embeddings"]) > 0:
            return results["embeddings"][0]
        return None

    def update_profile_vector(self, profile_id: str, preference_text: str):
        """Averages a new preference embedding into the existing profile vector."""
        emb_fn = get_emb_fn()
        new_emb = emb_fn([preference_text])[0]
        if hasattr(new_emb, "tolist"): new_emb = new_emb.tolist()

        current_emb = self.get_profile_embedding(profile_id)
        coll = get_collection(self.profile_coll_name)
        
        if current_emb is not None:
            # Running average: (current * 0.7) + (new * 0.3)
            updated_emb = [(0.7 * c + 0.3 * n) for c, n in zip(current_emb, new_emb)]
            coll.update(ids=[profile_id], embeddings=[updated_emb])
        else:
            coll.add(ids=[profile_id], embeddings=[new_emb], metadatas=[{"type": "user_preference"}])
        return True

    def search(self, collection_name: str, query_text: str, profile_id: str = None, n_results: int = 5, where: dict = None):
        collection = get_collection(collection_name)
        emb_fn = get_emb_fn()

        # 1. Content Vector
        query_embedding = emb_fn([query_text])[0]
        if hasattr(query_embedding, "tolist"): query_embedding = query_embedding.tolist()

        # 2. Collaborative Signal (Profile Vector)
        collab_embedding = self.get_profile_embedding(profile_id) if profile_id else None
        if collab_embedding is not None and hasattr(collab_embedding, "tolist"):
            collab_embedding = collab_embedding.tolist()

        # 3. Hybrid Blend
        if collab_embedding is not None:
            hybrid_embedding = [(0.7 * q + 0.3 * c) for q, c in zip(query_embedding, collab_embedding)]
        else:
            hybrid_embedding = query_embedding

        # 4. Retrieval
        results = collection.query(
            query_embeddings=[hybrid_embedding],
            n_results=n_results * 4,
            where=where,
            include=["documents", "metadatas", "distances"]
        )

        if not results or not results.get("ids") or len(results["ids"][0]) == 0:
            return []

        # 5. Weighted Reranking
        reranked = []
        for i in range(len(results["ids"][0])):
            meta = results["metadatas"][0][i]
            dist = results["distances"][0][i]
            sim_score = 1 - dist
            rating = float(meta.get("rating", 4.0))
            final_score = (sim_score * 0.7) + ((rating / 5.0) * 0.3)
            reranked.append({
                "id": results["ids"][0][i],
                "document": results["documents"][0][i],
                "metadata": meta,
                "score": final_score
            })

        reranked.sort(key=lambda x: x["score"], reverse=True)
        return reranked[:n_results]

# Single instance instance (lazy initialized)
recommender = HybridRecommender()

def query_vector_db(collection_name: str, query_text: str, n_results: int = 5, where: dict = None, profile_id: str = None):
    return recommender.search(collection_name, query_text, profile_id, n_results, where)

# Export constant keys for main.py list_collections if needed
COLLECTIONS = {
    "destinations": "destinations",
    "attractions": "attractions",
    "hotels": "hotels",
    "restaurants": "restaurants",
    "flights": "flights",
    "user_profiles": "user_profiles"
}

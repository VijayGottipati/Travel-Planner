from vector_db import COLLECTIONS, emb_fn
import chromadb

def seed_user_profiles():
    profile_coll = COLLECTIONS["user_profiles"]
    
    # Define "Ideal" vectors for different traveler types
    profiles = [
        {
            "id": "luxury",
            "text": "Ultra luxury five-star hotels with gourmet dining, elite spas, private transfers, and exclusive VIP museum tours with zero waiting time.",
            "meta": {"type": "high-end"}
        },
        {
            "id": "budget",
            "text": "Cheap affordable hostels, street food, public transport, free walking tours, and local hidden gems that are easy on the wallet.",
            "meta": {"type": "economic"}
        },
        {
            "id": "adventurer",
            "text": "Rugged outdoor activities, hiking trails, remote mountains, camping gear, and adrenaline-pumping extreme sports like paragliding.",
            "meta": {"type": "adventure"}
        }
    ]

    for p in profiles:
        emb = emb_fn([p["text"]])[0]
        profile_coll.upsert(
            ids=[p["id"]],
            embeddings=[emb],
            documents=[p["text"]],
            metadatas=[p["meta"]]
        )
    
    print(f"Seeded {len(profiles)} user profiles for collaborative filtering.")

if __name__ == "__main__":
    seed_user_profiles()

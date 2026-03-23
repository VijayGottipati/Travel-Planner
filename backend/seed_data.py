from vector_db import COLLECTIONS
import uuid

# Expanded Mock data with high-precision accommodation details
DATA = {
    "destinations": [
        {"text": "Barcelona, Spain - Coastal city with Gaudi architecture and beaches.", 
         "meta": {"name": "Barcelona", "country": "Spain", "budget": "medium", "tags": "culture, beach"}},
        {"text": "Madrid, Spain - The capital city known for its royal palaces and world-class museums.", 
         "meta": {"name": "Madrid", "country": "Spain", "budget": "medium", "tags": "culture, art"}},
        {"text": "Seville, Spain - Famous for flamenco dancing and Moorish heritage.", 
         "meta": {"name": "Seville", "country": "Spain", "budget": "low", "tags": "culture, history"}},
        {"text": "Tokyo, Japan - Busy capital with neon skyscrapers and historic temples.", 
         "meta": {"name": "Tokyo", "country": "Japan", "budget": "high", "tags": "tech, food"}},
        {"text": "Kyoto, Japan - Once the capital of Japan, famous for its numerous classical Buddhist temples.", 
         "meta": {"name": "Kyoto", "country": "Japan", "budget": "medium", "tags": "temples, nature"}},
        {"text": "Paris, France - Global center for art, fashion, gastronomy and culture.", 
         "meta": {"name": "Paris", "country": "France", "budget": "high", "tags": "romance, art, food"}},
        {"text": "London, UK - Standing on the River Thames, London is the capital of England.", 
         "meta": {"name": "London", "country": "UK", "budget": "high", "tags": "history, culture"}}
    ],
    "attractions": [
        {"text": "Sagrada Familia - Gaudi's masterpiece in Barcelona.", "meta": {"name": "Sagrada Familia", "city": "Barcelona", "price": 30, "rating": 4.9}},
        {"text": "Prado Museum - National art museum in Madrid.", "meta": {"name": "Prado Museum", "city": "Madrid", "price": 15, "rating": 4.8}},
        {"text": "Fushimi Inari - Famous torii gates in Kyoto.", "meta": {"name": "Fushimi Inari", "city": "Kyoto", "price": 0, "rating": 4.7}},
        {"text": "Eiffel Tower - Iconic landmark in Paris.", "meta": {"name": "Eiffel Tower", "city": "Paris", "price": 25, "rating": 4.9}},
        {"text": "Senso-ji Temple - Ancient Buddhist temple in Asakusa, Tokyo.", "meta": {"name": "Senso-ji", "city": "Tokyo", "price": 0, "rating": 4.6}}
    ],
    "hotels": [
        {
            "text": "The Grand Tokyo Palace - 5-star luxury in the heart of Shinjuku. 52 floors of absolute comfort.", 
            "meta": {
                "name": "Grand Tokyo Palace", 
                "city": "Tokyo", 
                "rate": 450, 
                "stars": 5, 
                "floors": 52, 
                "roomType": "Deluxe King Suite",
                "amenities": "Sky Pool, Spa, Michelin Dining",
                "rating": 5.0
            }
        },
        {
            "text": "Tokyo Sky Inn - Modern 4-star business hotel with 20 floors and city views.", 
            "meta": {
                "name": "Tokyo Sky Inn", 
                "city": "Tokyo", 
                "rate": 220, 
                "stars": 4, 
                "floors": 20, 
                "roomType": "Superior Queen",
                "amenities": "High-Speed WiFi, Gym",
                "rating": 4.2
            }
        },
        {
            "text": "Barcelona Beach Resort - Stunning 5-star beachfront hotel with 12 floors of mediterranean charm.", 
            "meta": {
                "name": "Barcelona Beach Resort", 
                "city": "Barcelona", 
                "rate": 380, 
                "stars": 5, 
                "floors": 12, 
                "roomType": "Ocean View Suite",
                "amenities": "Private Beach, Infinity Pool",
                "rating": 4.8
            }
        },
        {
            "text": "Gothic Quarter Boutique - 4-star historic stay inside a 5-floor renovated palace.", 
            "meta": {
                "name": "Gothic Boutique", 
                "city": "Barcelona", 
                "rate": 190, 
                "stars": 4, 
                "floors": 5, 
                "roomType": "Classic Double",
                "amenities": "Historic Cellar, Rooftop Bar",
                "rating": 4.5
            }
        },
        {
            "text": "Parisian Elegance - 5-star Haussmann style building with 8 floors near the Louvre.", 
            "meta": {
                "name": "Parisian Elegance", 
                "city": "Paris", 
                "rate": 550, 
                "stars": 5, 
                "floors": 8, 
                "roomType": "Royal Suite",
                "amenities": "Butler Service, Fine Art Decor",
                "rating": 4.9
            }
        }
    ],
    "restaurants": [
        {"text": "Sushi Dai - World famous sushi in Toyosu, Tokyo.", "meta": {"name": "Sushi Dai", "city": "Tokyo", "price": 40, "rating": 4.9}},
        {"text": "Le Comptoir - Classic French bistro in Paris.", "meta": {"name": "Le Comptoir", "city": "Paris", "price": 35, "rating": 4.6}}
    ],
    "flights": [
        {"text": "JFK to BCN - Barcelona flight.", "meta": {"origin": "JFK", "dest": "BCN", "price": 450, "type": "Outbound"}},
        {"text": "NRT to JFK - Tokyo return.", "meta": {"origin": "NRT", "dest": "JFK", "price": 600, "type": "Return"}}
    ]
}

def seed():
    print("Re-Seeding ChromaDB with Detailed Accommodation data...")
    for coll_name, items in DATA.items():
        coll = COLLECTIONS[coll_name]
        existing = coll.get()
        if existing['ids']:
            coll.delete(ids=existing['ids'])
            
        ids = [str(uuid.uuid4()) for _ in range(len(items))]
        texts = [item["text"] for item in items]
        metas = [item["meta"] for item in items]
        
        coll.add(ids=ids, documents=texts, metadatas=metas)
        print(f"Added {len(ids)} items to {coll_name}")

if __name__ == "__main__":
    seed()

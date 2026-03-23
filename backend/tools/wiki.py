"""
Wikipedia API — fetches real descriptions and "famous for" info for places.
100% free, no API key needed.
Docs: https://www.mediawiki.org/wiki/API:Main_page
"""
import requests

WIKI_API = "https://en.wikipedia.org/w/api.php"

def get_place_info(place_name: str, city: str = None) -> dict:
    """
    Get a real description and summary for a place from Wikipedia.
    """
    query = f"{place_name} {city}" if city else place_name
    
    try:
        # Step 1: Search for the page
        search_r = requests.get(WIKI_API, params={
            "action": "query",
            "list": "search",
            "srsearch": query,
            "format": "json",
            "srlimit": 1
        }, timeout=10)
        search_data = search_r.json()
        results = search_data.get("query", {}).get("search", [])
        
        if not results:
            return {"description": "", "famous_for": "", "source": "Not found"}
        
        title = results[0]["title"]
        
        # Step 2: Get the extract (summary)
        extract_r = requests.get(WIKI_API, params={
            "action": "query",
            "titles": title,
            "prop": "extracts",
            "exintro": True,
            "explaintext": True,
            "format": "json"
        }, timeout=10)
        r = extract_r.json()
        if not r or "query" not in r:
             return {"description": "", "famous_for": "", "source": "Not found"}
             
        pages = r.get("query", {}).get("pages", {})
        
        for page_id, page in pages.items():
            extract = page.get("extract", "")
            # Take first 2 sentences as description
            sentences = extract.split(". ")
            description = ". ".join(sentences[:2]) + "." if sentences else ""
            famous_for = sentences[0] if sentences else ""
            
            return {
                "title": title,
                "description": description[:300],
                "famous_for": famous_for[:150],
                "wiki_url": f"https://en.wikipedia.org/wiki/{title.replace(' ', '_')}",
                "source": "Wikipedia"
            }
    except Exception as e:
        print(f"Wikipedia Error: {e}")
    
    return {"description": "", "famous_for": "", "source": "Error"}

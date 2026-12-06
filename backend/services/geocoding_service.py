
import requests
from functools import lru_cache

NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"

# Replace with your own contact email before using publicly.
HEADERS = {
    "User-Agent": "Trinetra-Disaster-Management/1.0 (student project; contact: studentss1432@gmail.com)"
}


@lru_cache(maxsize=200)
def search_location(query: str):
    params = {
        "q": query,
        "format": "jsonv2",
        "addressdetails": 1,
        "limit": 5,
        "countrycodes": "in"
    }

    try:
        response = requests.get(
            NOMINATIM_URL,
            params=params,
            headers=HEADERS,
            timeout=15
        )
        response.raise_for_status()
        data = response.json()

        results = []

        for item in data:
            address = item.get("address", {})

            results.append({
                "name": item.get("name") or item.get("display_name", "").split(",")[0],
                "display_name": item.get("display_name"),
                "latitude": float(item["lat"]),
                "longitude": float(item["lon"]),
                "city": (
                    address.get("city")
                    or address.get("town")
                    or address.get("village")
                    or address.get("municipality")
                ),
                "district": address.get("state_district"),
                "state": address.get("state"),
                "country": address.get("country"),
                "osm_type": item.get("osm_type"),
                "osm_id": item.get("osm_id")
            })

        return results

    except requests.RequestException as error:
        raise RuntimeError(f"Location service unavailable: {error}")

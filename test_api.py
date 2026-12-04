
import os
import requests
from dotenv import load_dotenv

load_dotenv()

params = {
    "engine": "google_flights",
    "departure_id": "CGK",
    "arrival_id": "DTB",
    "outbound_date": "2026-12-19",
    "type": 2,
    "stops": 1,
    "currency": "IDR",
    "hl": "en",
    "gl": "id",
    "adults": 1,
    "travel_class": 1,
    "no_cache": "true",
    "api_key": os.getenv("SERPAPI_API_KEY")
}

response = requests.get(
    "https://serpapi.com/search.json",
    params=params,
    timeout=90
)

data = response.json()

print("HTTP Status:", response.status_code)
print("API Status:", data.get("search_metadata", {}).get("status"))
print("Error:", data.get("error", "Tidak ada error"))

flights = (
    data.get("best_flights", [])
    + data.get("other_flights", [])
)

print("Jumlah hasil:", len(flights))

for flight in flights:
    print("--------------------")
    print("Harga:", flight.get("price"))
    for segment in flight.get("flights", []):
        print("Maskapai:", segment.get("airline"))
        print("Nomor:", segment.get("flight_number"))
        print("Berangkat:", segment.get("departure_airport"))
        print("Tiba:", segment.get("arrival_airport"))

import os
import requests
import pandas as pd
import json

API_KEY = os.environ.get("OPENAQ_API_KEY")
if not API_KEY:
    raise SystemExit(
        "ERROR: OPENAQ_API_KEY environment variable not set.\n"
        "Run: $env:OPENAQ_API_KEY='your_key_here'"
    )

BASE_URL = "https://api.openaq.org/v3/locations"
BBOX = "72.75,18.35,73.35,19.35"
HEADERS = {"X-API-Key": API_KEY}


def fetch_all_locations(bbox):
    all_results = []
    page = 1
    limit = 100

    while True:
        params = {"bbox": bbox, "limit": limit, "page": page}
        resp = requests.get(BASE_URL, headers=HEADERS, params=params, timeout=30)

        if resp.status_code != 200:
            print(f"Request failed: {resp.status_code} - {resp.text}")
            break

        payload = resp.json()
        results = payload.get("results", [])
        if not results:
            break

        all_results.extend(results)
        found = payload.get("meta", {}).get("found", 0)
        print(f"Page {page}: got {len(results)} stations (found so far: {len(all_results)})")

        if len(all_results) >= found or len(results) < limit:
            break
        page += 1

    return all_results


def summarize(locations):
    rows = []
    for loc in locations:
        coords = loc.get("coordinates", {})
        params = [s["parameter"]["name"] for s in loc.get("sensors", [])]
        rows.append({
            "id": loc.get("id"),
            "name": loc.get("name"),
            "locality": loc.get("locality"),
            "latitude": coords.get("latitude"),
            "longitude": coords.get("longitude"),
            "provider": loc.get("provider", {}).get("name"),
            "parameters": ", ".join(sorted(set(params))),
            "datetime_last": loc.get("datetimeLast", {}).get("utc") if loc.get("datetimeLast") else None,
        })
    return pd.DataFrame(rows)


if __name__ == "__main__":
    print(f"Querying OpenAQ for bounding box: {BBOX}")
    locations = fetch_all_locations(BBOX)
    print(f"\nTotal stations found: {len(locations)}")

    if not locations:
        print("\nNo stations found. Try widening BBOX.")
    else:
        df = summarize(locations)
        os.makedirs("../data/raw", exist_ok=True)
        df.to_csv("../data/raw/stations_raw.csv", index=False)

        print("\n--- Station summary ---")
        print(df[["id", "name", "locality", "latitude", "longitude", "parameters", "datetime_last"]].to_string(index=False))

        pm_stations = df[df["parameters"].str.contains("pm25|pm10", case=False, na=False)]
        print(f"\nStations measuring PM2.5 and/or PM10: {len(pm_stations)} out of {len(df)}")
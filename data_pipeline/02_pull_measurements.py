import os
import time
import requests
import pandas as pd
API_KEY = os.environ.get("OPENAQ_API_KEY")
if not API_KEY:
    raise SystemExit("ERROR: OPENAQ_API_KEY not set in this terminal session.")
HEADERS = {"X-API-Key": API_KEY}
BASE_URL = "https://api.openaq.org/v3"
DATE_FROM = "2026-06-23"   
DATE_TO = "2026-07-23"     #
def get_sensors(location_id):
    url = f"{BASE_URL}/locations/{location_id}/sensors"
    resp = requests.get(url, headers=HEADERS, timeout=30)
    if resp.status_code != 200:
        print(f"  Failed to get sensors for location {location_id}: {resp.status_code}")
        return []
    return resp.json().get("results", [])
def get_daily_measurements(sensor_id):
    url = f"{BASE_URL}/sensors/{sensor_id}/measurements/daily"
    params = {"date_from": DATE_FROM, "date_to": DATE_TO, "limit": 100}
    resp = requests.get(url, headers=HEADERS, params=params, timeout=30)
    if resp.status_code != 200:
        print(f"    Failed to get measurements for sensor {sensor_id}: {resp.status_code}")
        return []
    return resp.json().get("results", [])
if __name__ == "__main__":
    stations = pd.read_csv("../data/raw/stations_raw.csv")
    all_rows = []
    for _, station in stations.iterrows():
        loc_id = station["id"]
        loc_name = station["name"]
        print(f"Station {loc_id} - {loc_name}")
        sensors = get_sensors(loc_id)
        time.sleep(0.5)  
        for sensor in sensors:
            param_name = sensor.get("parameter", {}).get("name", "")
            if param_name not in ("pm25", "pm10"):
                continue
            sensor_id = sensor["id"]
            readings = get_daily_measurements(sensor_id)
            time.sleep(0.5)
            for r in readings:
                all_rows.append({
                    "station_id": loc_id,
                    "station_name": loc_name,
                    "latitude": station["latitude"],
                    "longitude": station["longitude"],
                    "parameter": param_name,
                    "date": r.get("period", {}).get("datetimeFrom", {}).get("utc"),
                    "value": r.get("value"),
                })
            print(f"  {param_name}: {len(readings)} daily readings")

    df = pd.DataFrame(all_rows)
    os.makedirs("../data/processed", exist_ok=True)
    df.to_csv("../data/processed/measurements_30day.csv", index=False)
    print(f"\nSaved {len(df)} total rows to data/processed/measurements_30day.csv")
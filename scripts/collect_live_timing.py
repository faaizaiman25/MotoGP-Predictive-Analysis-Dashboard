import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import requests

PROJECT_ROOT = Path(__file__).resolve().parent.parent
API_URL = "https://api.motogp.pulselive.com/motogp/v1/timing-gateway/livetiming-lite"
OUTPUT_DIR = PROJECT_ROOT / "data" / "raw"
OUTPUT_FILE = OUTPUT_DIR / "motogp_live_timing_latest.csv"


def main():
    print("=" * 65)
    print("MotoGP Live Timing Collector")
    print("=" * 65)

    headers = {
        "User-Agent": "Mozilla/5.0 (compatible; MotoGP-FYP-Educational-Project/1.0)"
    }

    try:
        response = requests.get(API_URL, headers=headers, timeout=30)
        print("HTTP STATUS:", response.status_code)
        response.raise_for_status()
        payload = response.json()
    except requests.RequestException as exc:
        print("API request failed:", exc)
        return 1
    except ValueError as exc:
        print("API response was not valid JSON:", exc)
        return 1

    head = payload.get("head") or {}
    riders_payload = payload.get("rider") or {}

    if isinstance(riders_payload, dict):
        rider_items = list(riders_payload.values())
    elif isinstance(riders_payload, list):
        rider_items = riders_payload
    else:
        rider_items = []

    fetched_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    records = []

    for rider in rider_items:
        if not isinstance(rider, dict):
            continue

        records.append({
            "fetched_at_utc": fetched_at,
            "event_name": head.get("event_tv_name"),
            "session_name": head.get("session_shortname"),
            "session_status": head.get("session_status_name"),
            "order": rider.get("order"),
            "rider_id": rider.get("rider_id"),
            "rider_number": rider.get("rider_number"),
            "rider_shortname": rider.get("rider_shortname"),
            "rider_name": rider.get("rider_name"),
            "rider_surname": rider.get("rider_surname"),
            "rider_nation": rider.get("rider_nation"),
            "position": rider.get("pos"),
            "lap_time": rider.get("lap_time"),
            "number_of_laps": rider.get("num_lap"),
            "last_lap_time": rider.get("last_lap_time"),
            "last_lap": rider.get("last_lap"),
            "status_name": rider.get("status_name"),
            "status_id": rider.get("status_id"),
            "gap_first": rider.get("gap_first"),
            "gap_previous": rider.get("gap_prev"),
            "on_pit": rider.get("on_pit"),
            "team_name": rider.get("team_name"),
            "bike_name": rider.get("bike_name"),
            "bike_id": rider.get("bike_id"),
        })

    if not records:
        print("No rider records found. No CSV was written.")
        print("Response keys:", list(payload.keys()))
        return 2

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    df = pd.DataFrame(records)
    df.to_csv(OUTPUT_FILE, index=False, encoding="utf-8-sig")

    print("EVENT:", head.get("event_tv_name"))
    print("SESSION:", head.get("session_shortname"))
    print("SESSION STATUS:", head.get("session_status_name"))
    print("RIDER RECORDS:", len(df))
    print("CSV SAVED:", OUTPUT_FILE)
    print()
    print("First rider:")
    print(df.head(1).to_string(index=False))
    print()
    print("Note: this is a point-in-time snapshot. Re-run during an active session")
    print("to collect a new snapshot; this script does not stream continuously.")

    return 0


if __name__ == "__main__":
    sys.exit(main())

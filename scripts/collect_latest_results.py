
import time
import requests
import pandas as pd
from pathlib import Path

BASE_URL = "https://api.motogp.pulselive.com/motogp/v1"

HEADERS = {
    "Origin": "https://www.motogp.com",
    "Referer": "https://www.motogp.com/",
    "Accept": "application/json",
}

PROJECT_ROOT = Path(__file__).resolve().parents[1]
OUTPUT_FILE = PROJECT_ROOT / "data" / "raw" / "motogp_latest_results_2026.csv"

api = requests.Session()
api.headers.update(HEADERS)


def get_json(endpoint, params=None):
    response = api.get(
        f"{BASE_URL}/{endpoint}",
        params=params,
        timeout=30
    )
    response.raise_for_status()
    return response.json()


def main():
    print("Starting MotoGP Latest Results Collector...")

    # 1. Get 2026 season
    seasons = get_json("results/seasons")

    season = next(
        (s for s in seasons if s.get("year") == 2026),
        None
    )

    if not season:
        raise RuntimeError("MotoGP 2026 season not found")

    season_id = season["id"]
    print("Season:", season["year"])

    # 2. Get completed events
    events = get_json(
        "results/events",
        {
            "seasonUuid": season_id,
            "isFinished": "true"
        }
    )

    print("Completed events:", len(events))

    records = []

    # 3. Process each event
    for event in events:
        event_id = event["id"]
        event_name = event.get("name")
        country = event.get("country", {}).get("name")
        circuit = event.get("circuit", {}).get("name")

        print("\nEvent:", event_name)

        try:
            categories = get_json(
                "results/categories",
                {"eventUuid": event_id}
            )

            category = next(
                (
                    c for c in categories
                    if c.get("legacy_id") == 3
                ),
                None
            )

            if not category:
                print("MotoGP category not found. Skipping.")
                continue

            sessions = get_json(
                "results/sessions",
                {
                    "eventUuid": event_id,
                    "categoryUuid": category["id"]
                }
            )

            # Only collect completed Sprint and GP races
            race_sessions = [
                s for s in sessions
                if s.get("type") in ("SPR", "RAC")
                and s.get("status") == "FINISHED"
            ]

            for session in race_sessions:
                session_id = session["id"]
                session_type = session["type"]

                print("  Collecting:", session_type)

                try:
                    result = get_json(
                        f"results/session/{session_id}/classification"
                    )

                    classifications = result.get(
                        "classification", []
                    )

                    for item in classifications:
                        rider = item.get("rider") or {}
                        team = item.get("team") or {}
                        constructor = item.get("constructor") or {}
                        best_lap = item.get("best_lap") or {}
                        gap = item.get("gap") or {}

                        records.append({
                            "season_year": 2026,
                            "event_id": event_id,
                            "event_name": event_name,
                            "event_short_name": event.get("short_name"),
                            "country": country,
                            "circuit_name": circuit,
                            "session_id": session_id,
                            "session_type": session_type,
                            "session_date": session.get("date"),
                            "session_status": session.get("status"),
                            "position": item.get("position"),
                            "rider_name": rider.get("full_name"),
                            "rider_number": rider.get("number"),
                            "rider_country": (
                                rider.get("country") or {}
                            ).get("name"),
                            "team_name": team.get("name"),
                            "constructor_name": constructor.get("name"),
                            "best_lap_number": best_lap.get("number"),
                            "best_lap_time": best_lap.get("time"),
                            "total_laps": item.get("total_laps"),
                            "top_speed": item.get("top_speed"),
                            "gap_to_first": gap.get("first"),
                            "gap_to_previous": gap.get("prev"),
                            "status": item.get("status"),
                        })

                    print("    Riders:", len(classifications))

                except requests.RequestException as error:
                    print("    Session API error:", error)

                time.sleep(0.2)

        except requests.RequestException as error:
            print("  Event API error:", error)

    # 4. Save CSV
    if not records:
        print("\nNo race classification records collected.")
        return

    df = pd.DataFrame(records)

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUTPUT_FILE, index=False, encoding="utf-8-sig")

    print("\n========== COLLECTION SUMMARY ==========")
    print("Total records:", len(df))
    print("Total columns:", len(df.columns))
    print("Sprint records:", len(df[df["session_type"] == "SPR"]))
    print("Race records:", len(df[df["session_type"] == "RAC"]))
    print("Events:", df["event_name"].nunique())
    print("Output:", OUTPUT_FILE)


if __name__ == "__main__":
    main()

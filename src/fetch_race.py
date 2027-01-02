"""Download one F1 race from OpenF1 and save it to data/<session_key>/.

  python src/fetch_race.py                               2025 race in Italy (Imola)
  python src/fetch_race.py --year 2024 --country Japan   another race
  python src/fetch_race.py --circuit "Las Vegas"         a race by its track

If a download stops partway, run the same command again: files already saved are skipped.
"""
import argparse, json, sys, time
from pathlib import Path
import httpx

p = argparse.ArgumentParser()
p.add_argument("--year", type=int, default=2025)
p.add_argument("--country", default="Italy")
p.add_argument("--circuit", help='track name, such as "Las Vegas", for countries with several races')
p.add_argument("--session", default="Race", help='session name, such as "Race" or "Sprint"')
p.add_argument("--force", action="store_true", help="download everything again, even files already saved")
args = p.parse_args()

client = httpx.Client(base_url="https://api.openf1.org/v1", timeout=60)

def get(endpoint, **params):
    for attempt in range(5):
        try:
            r = client.get(f"/{endpoint}", params=params)
        except httpx.TransportError:             # timeout or dropped connection: retry too
            time.sleep(2 ** attempt)
            continue
        if r.status_code == 429:                 # rate limited: back off and retry
            time.sleep(2 ** attempt)
            continue
        if r.status_code == 404:                 # OpenF1 uses 404 for "no results"
            return []
        r.raise_for_status()
        time.sleep(0.4)                          # be polite to the free API
        return r.json()
    raise RuntimeError(f"Gave up on {endpoint}")

def save(path, rows, label):
    tmp = path.with_suffix(".tmp")               # rename at the end, so a stopped run leaves no half file
    tmp.write_text(json.dumps(rows))
    tmp.replace(path)
    print(f"  {label:<16} {len(rows):>8,} rows")

def download(path, label, endpoint, **params):
    if not args.force and path.exists() and path.stat().st_size > 2:   # 2 bytes = "[]", worth retrying
        print(f"  {label:<16}  already saved")
        return
    save(path, get(endpoint, **params), label)

sessions = get("sessions", year=args.year, session_name=args.session,
               **({"circuit_short_name": args.circuit} if args.circuit else {"country_name": args.country}))
if not sessions:
    sys.exit("No session found. Check --year, --country, --circuit and --session.")
s = sessions[0]
key = s["session_key"]
print(f"{s['year']} {s['country_name']} {s['session_name']} at {s['circuit_short_name']} (session_key={key})")

out = Path("data") / str(key)
(out / "location").mkdir(parents=True, exist_ok=True)
save(out / "session.json", [s], "session")

for name in ["drivers", "laps", "stints", "pit", "position", "intervals", "race_control", "weather"]:
    download(out / f"{name}.json", name, name, session_key=key)

# Car X/Y positions (~3.7 Hz), one file per driver because this data is large
for d in json.loads((out / "drivers.json").read_text()):
    n = d["driver_number"]
    download(out / "location" / f"{n}.json", f"location {d['name_acronym']}",
             "location", session_key=key, driver_number=n)

print(f"\nDone. Saved to {out}")
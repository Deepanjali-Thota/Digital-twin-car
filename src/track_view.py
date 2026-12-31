"""Watch one car drive the race on a 2D track map, in your web browser.

  python src/track_view.py 9987                  the winner's car
  python src/track_view.py 9987 --driver NOR     another driver (code or car number)

Writes one self-contained HTML file into data/<session_key>/ and opens it.
"""
import argparse
import json
import webbrowser
from pathlib import Path

import numpy as np

from race_state import RETIRED_AFTER_S, Race
from tower import fmt_lap

STEP_S = 0.2          # one saved car position every 0.2 s; the browser fills in between
SMOOTH_S = 0.4        # OpenF1 timestamps jitter, which would make the car stutter
UNITS_PER_M = 10      # OpenF1 positions are in 1/10 metre
TEMPLATE = Path(__file__).with_name("track_view.html")


def car_path(race: Race, driver: int, start: float, end: float):
    """x, y (metres), speed (km/h) and height (metres) every STEP_S.

    Smooths how far along its path the car is, not x and y, so corners are not cut.
    """
    times, cols = race.location._index.get(driver, (np.array([]), {}))
    if len(times) == 0:
        return None
    x, y, z = (cols[c].astype(float) for c in "xyz")
    ok = ((x != 0) | (y != 0)) & (times >= start - 5) & (times <= end + 5)   # (0, 0) = no position
    times, x, y, z = times[ok], x[ok] / UNITS_PER_M, y[ok] / UNITS_PER_M, z[ok] / UNITS_PER_M
    if len(times) < 2:
        return None
    dist = np.concatenate([[0], np.cumsum(np.hypot(np.diff(x), np.diff(y)))])

    grid = np.arange(start, end, STEP_S)
    half = int(4 * SMOOTH_S / STEP_S)
    kernel = np.exp(-0.5 * (np.arange(-half, half + 1) * STEP_S / SMOOTH_S) ** 2)
    padded = start + STEP_S * np.arange(-half, len(grid) + half)
    smooth = np.convolve(np.interp(padded, times, dist), kernel / kernel.sum(), mode="valid")

    speed = np.gradient(smooth, STEP_S) * 3.6
    return np.interp(smooth, dist, x), np.interp(smooth, dist, y), speed, np.interp(smooth, dist, z)


def points(path) -> list:
    return np.column_stack(path[:2]).round(1).tolist() if path else []


def track_outline(race: Race) -> list:
    """The racing line, from the fastest lap of the race."""
    lap = race._laps.loc[race._laps["lap_duration"].idxmin()]
    return points(car_path(race, int(lap["driver_number"]), lap["start"], lap["end"]))


def pit_lane(race: Race, driver: int) -> list:
    """The way through the pits, from this car's first stop."""
    times, cols = race.stops._index.get(driver, ([], {}))
    if len(times) == 0:
        return []
    stop = race.pits.at(times[0], driver)
    return points(car_path(race, driver, stop["t"], stop["t"] + float(stop["dur"])))


def info_changes(race: Race, driver: int, start: float, end: float) -> list:
    """[time, info] each time something shown beside the map changes."""
    changes = []
    for t in np.arange(start, end, 1.0):
        state = race.state_at(t)
        car = next(c for c in state.cars if c.driver_number == driver)
        info = {
            "lap": car.lap,
            "position": car.position,
            "last": fmt_lap(car.last_lap),
            "tyre": (car.compound or "-").capitalize(),
            "status": state.track_status,
            "car": "Out of the race" if car.retired else "In the pits" if car.in_pit else "On track",
        }
        if not changes or changes[-1][1] != info:
            changes.append([round(float(t - start), 1), info])
    return changes


def find_driver(race: Race, wanted: str | None) -> int | None:
    if wanted is None:
        return race.state_at(race.end_s + 1).cars[0].driver_number
    for num, d in race.drivers.items():
        if wanted.upper() in (str(num), d.get("name_acronym")):
            return int(num)
    return None


def main():
    p = argparse.ArgumentParser()
    p.add_argument("session_key")
    p.add_argument("--driver", help="driver code or car number, such as NOR or 4 (default: the winner)")
    p.add_argument("--no-open", action="store_true", help="only write the file, do not open the browser")
    a = p.parse_args()

    folder = Path("data") / a.session_key
    if not (folder / "session.json").exists():
        p.error(f"no race data in {folder}. Run from the repository root, and fetch the race first.")

    print("Loading race data...")
    race = Race(folder)
    driver = find_driver(race, a.driver)
    if driver is None:
        codes = ", ".join(sorted(str(d.get("name_acronym")) for d in race.drivers.values()))
        p.error(f"no driver {a.driver} in this race. Choose from: {codes}")

    start = race.start_s - 5
    last_lap = race._laps[race._laps["driver_number"] == driver].iloc[-1]
    end = float(last_lap["end"]) + 5
    if np.isnan(end):       # never finished that lap: keep going until the car counts as retired
        end = min(race.end_s, race.start_s if np.isnan(last_lap["start"]) else float(last_lap["start"])
                  + 2 * RETIRED_AFTER_S)
    path = car_path(race, driver, start, end)
    if path is None:
        p.error(f"no car positions for driver {a.driver or driver} in {folder / 'location'}")

    d, s = race.drivers[driver], race.session
    code = d.get("name_acronym") or str(driver)
    data = {
        "title": f"{s.get('circuit_short_name')} {s.get('year')}",
        "driver": d.get("full_name") or code,
        "number": driver,
        "team": d.get("team_name") or "",
        "colour": "#" + (d.get("team_colour") or "888888"),
        "totalLaps": race.total_laps,
        "step": STEP_S,
        "track": track_outline(race),
        "pit": pit_lane(race, driver),
        "path": points(path),
        "speed": path[2].round().astype(int).tolist(),
        "info": info_changes(race, driver, start, end),
    }
    blob = json.dumps(data, separators=(",", ":")).replace("<", "\\u003c")
    out = folder / f"track_view_{code}.html"
    out.write_text(TEMPLATE.read_text(encoding="utf-8").replace("__DATA__", blob), encoding="utf-8")
    print(f"Track view saved to {out}")
    if not a.no_open:
        webbrowser.open(out.resolve().as_uri())


if __name__ == "__main__":
    main()

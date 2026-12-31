"""Drive a lap yourself, from the cockpit, around the track of a downloaded race.

  python src/drive.py 9987

The track and the car you race against both come from the fastest lap of that race.
Writes one self-contained HTML file into data/<session_key>/ and opens it.
"""
import argparse
import json
import webbrowser
from pathlib import Path

import numpy as np

from race_state import Race
from track_view import STEP_S, car_path

SPACING_M = 4         # distance between track points
SMOOTH_M = 6          # rounds off the straight pieces between position samples
TEMPLATE = Path(__file__).with_name("drive.html")


def smooth_loop(values: np.ndarray, sigma: float) -> np.ndarray:
    """Gaussian smoothing for values that go round in a circle."""
    n = len(values)
    away = np.minimum(np.arange(n), n - np.arange(n))
    kernel = np.exp(-0.5 * (away / sigma) ** 2)
    return np.real(np.fft.ifft(np.fft.fft(values) * np.fft.fft(kernel / kernel.sum())))


def build_track(race: Race, driver: int, start: float, end: float):
    """Evenly spaced [x, y, height, time] around the lap, or None without positions."""
    path = car_path(race, driver, start, end)
    if path is None:
        return None
    x, y, _, z = (np.append(v, v[0]) for v in path)      # close the loop
    times = np.append(np.arange(len(x) - 1) * STEP_S, end - start)
    dist = np.concatenate([[0], np.cumsum(np.hypot(np.diff(x), np.diff(y)))])
    n = round(dist[-1] / SPACING_M)
    at = np.arange(n) * dist[-1] / n
    sigma = SMOOTH_M / SPACING_M
    x, y = (smooth_loop(np.interp(at, dist, v), sigma) for v in (x, y))
    z = smooth_loop(np.interp(at, dist, z), 4 * sigma)
    return np.column_stack([x - x.mean(), y - y.mean(), z - z.min(), np.interp(at, dist, times)])


def main():
    p = argparse.ArgumentParser()
    p.add_argument("session_key")
    p.add_argument("--no-open", action="store_true", help="only write the file, do not open the browser")
    a = p.parse_args()

    folder = Path("data") / a.session_key
    if not (folder / "session.json").exists():
        p.error(f"no race data in {folder}. Run from the repository root, and fetch the race first.")

    print("Loading race data...")
    race = Race(folder)
    lap = race._laps.loc[race._laps["lap_duration"].idxmin()]
    driver = int(lap["driver_number"])
    track = build_track(race, driver, float(lap["start"]), float(lap["start"] + lap["lap_duration"]))
    if track is None:
        p.error(f"no car positions for driver {driver} in {folder / 'location'}")

    d = race.drivers[driver]
    compound, age = race._tyre(driver, int(lap["lap_number"]))
    data = {
        "title": f"{race.session.get('circuit_short_name')} {race.session.get('year')}",
        "rival": d.get("name_acronym") or str(driver),
        "rivalColour": d.get("team_colour") or "888888",
        "rivalLap": float(lap["lap_duration"]),
        "rivalTyre": (compound or "-").capitalize(),
        "rivalTyreAge": age,
        "track": track.round(2).tolist(),
    }
    blob = json.dumps(data, separators=(",", ":")).replace("<", "\\u003c")
    out = folder / "drive.html"
    out.write_text(TEMPLATE.read_text(encoding="utf-8").replace("__DATA__", blob), encoding="utf-8")
    print(f"Simulator saved to {out}")
    if not a.no_open:
        webbrowser.open(out.resolve().as_uri())


if __name__ == "__main__":
    main()

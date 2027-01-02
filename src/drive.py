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
from track_view import STEP_S, UNITS_PER_M, car_path

SPACING_M = 4         # distance between track points
SMOOTH_M = 6          # rounds off the straight pieces between position samples
# Street tracks raced at night. The rough place of the Las Vegas Sphere, in metres from the middle of the track.
CITY_TRACKS = {"Las Vegas": {"sphere": [435, 535]}}
TEMPLATE = Path(__file__).with_name("drive.html")


def smooth_loop(values: np.ndarray, sigma: float) -> np.ndarray:
    """Gaussian smoothing for values that go round in a circle."""
    n = len(values)
    away = np.minimum(np.arange(n), n - np.arange(n))
    kernel = np.exp(-0.5 * (away / sigma) ** 2)
    return np.real(np.fft.ifft(np.fft.fft(values) * np.fft.fft(kernel / kernel.sum())))


def build_track(race: Race, driver: int, start: float, end: float):
    """Evenly spaced [x, y, height, time] around the lap, and its middle; None without positions."""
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
    middle = np.array([x.mean(), y.mean()])
    return np.column_stack([x - middle[0], y - middle[1], z - z.min(), np.interp(at, dist, times)]), middle


def beside_track(track: np.ndarray, points: np.ndarray) -> tuple:
    """Nearest track point and distance to its left, in metres, for each [x, y]."""
    line = track[:, :2]
    ahead = np.roll(line, -1, axis=0) - np.roll(line, 1, axis=0)
    ahead /= np.hypot(*ahead.T)[:, None]
    near = ((points[:, None] - line[None]) ** 2).sum(axis=2).argmin(axis=1)
    off = points - line[near]
    return near, ahead[near, 0] * off[:, 1] - ahead[near, 1] * off[:, 0]


def pit_lane(race: Race, track: np.ndarray, middle: np.ndarray, driver: int) -> list:
    """[track point, metres to the left] along the pit lane, where it is clear of the track."""
    times, _ = race.stops._index.get(driver, ([], {}))
    if len(times) == 0:
        return []
    stop = race.pits.at(times[0], driver)
    path = car_path(race, driver, stop["t"], stop["t"] + float(stop["dur"]))
    if path is None:
        return []
    near, left = beside_track(track, np.column_stack(path[:2]) - middle)
    n, main = len(track), np.sign(np.median(left))
    lane = {}
    for i, d in zip(near, left):
        if d * main > 10.5:                  # nearer than this it is the way in or out
            lane.setdefault(int(i), float(d))
    if len(lane) < 5:
        return []
    keys = np.array(sorted(lane))
    first = keys[(np.diff(np.append(keys, keys[0] + n)).argmax() + 1) % len(keys)]      # start after the biggest gap
    steps = np.sort((keys - first) % n)
    lefts = [lane[int((first + k) % n)] for k in steps]
    return [[int((first + k) % n), round(float(np.interp(k, steps, lefts)), 2)] for k in range(steps[-1] + 1)]


def grid_spots(race: Race, track: np.ndarray, middle: np.ndarray) -> list:
    """Track points where cars stood on the grid just before the start."""
    cars = [race.location.at(race.start_s - 3, int(n)) for n in race.drivers]
    spots = np.array([[c["x"], c["y"]] for c in cars if c and (c["x"] or c["y"])], dtype=float).reshape(-1, 2)
    if len(spots) == 0:
        return []
    near, left = beside_track(track, spots / UNITS_PER_M - middle)
    return sorted({int(i) for i, d in zip(near, left) if abs(d) < 5})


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
    built = build_track(race, driver, float(lap["start"]), float(lap["start"] + lap["lap_duration"]))
    if built is None:
        p.error(f"no car positions for driver {driver} in {folder / 'location'}")

    track, middle = built
    d = race.drivers[driver]
    compound, age = race._tyre(driver, int(lap["lap_number"]))
    sectors = [float(lap[f"duration_sector_{k}"]) for k in (1, 2, 3)]      # NaN when not published
    circuit = race.session.get("circuit_short_name")
    data = {
        "title": f"{circuit} {race.session.get('year')}",
        "rival": d.get("name_acronym") or str(driver),
        "rivalName": d.get("last_name") or d.get("name_acronym") or f"car {driver}",
        "rivalColour": d.get("team_colour") or "888888",
        "rivalLap": float(lap["lap_duration"]),
        "sectors": sectors if all(t > 0 for t in sectors) else None,
        "rivalTyre": (compound or "-").capitalize(),
        "rivalTyreAge": age,
        "track": track.round(2).tolist(),
        "pit": pit_lane(race, track, middle, driver),
        "grid": grid_spots(race, track, middle),
        "city": circuit in CITY_TRACKS,
        **CITY_TRACKS.get(circuit, {}),
    }
    blob = json.dumps(data, separators=(",", ":")).replace("<", "\\u003c")
    out = folder / "drive.html"
    out.write_text(TEMPLATE.read_text(encoding="utf-8").replace("__DATA__", blob), encoding="utf-8")
    print(f"Simulator saved to {out}")
    if not a.no_open:
        webbrowser.open(out.resolve().as_uri())


if __name__ == "__main__":
    main()

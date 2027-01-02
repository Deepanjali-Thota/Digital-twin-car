# Digital-twin-car

**[Play it in your browser](https://deepanjali-thota.github.io/Digital-twin-car/)**: drive Imola or Las Vegas with the keyboard or your hands.

> **Note:** This is just a fan game, made for fun. The race data is not used for profit, and the project is not affiliated with Formula 1. Credit for the original race data goes to [Formula 1](https://www.formula1.com). It comes to this project through [OpenF1](https://openf1.org), licensed [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/).

The goal is to build a model which acts as a digital twin to an automobile using python based tools like pandas and numpy. We are processing the sensor data received to the car annd build a model on how the car is supposed to act in different conditions.

## Setup

```
pip install -r requirements.txt
```

## Usage

Run everything from the repository root, because the scripts read and write `data/` relative to it. The 2025 race at Imola (session `9987`) is already included.

```
python src/tower.py 9987               # final classification
python src/tower.py 9987 --lap 30      # when the leader starts lap 30
python src/tower.py 9987 --replay      # replay the race at 20x (Ctrl+C to stop)
python src/track_view.py 9987          # watch the winner's car drive the track, in your browser
python src/drive.py 9987               # drive the track yourself from the cockpit, in your browser
python src/build_site.py 9987 9858     # build the website version into docs/, with both tracks
python src/check_race.py 9987          # race summary, and saves a track map
python src/fetch_race.py               # download a race from OpenF1
```

To download a different race, pass its year and country, such as `python src/fetch_race.py --year 2024 --country Japan`, or its track, such as `--circuit "Las Vegas"`. The website also uses the 2025 race in Las Vegas (session `9858`), which is not included because of its size, so download it before you build the website. If a download stops partway, run the same command again and it skips the files already saved. Add `--force` to download everything again.

### Driving

`drive.py` puts you in the cockpit on the track from the race data, against the real fastest lap. Drive with the arrow keys or WASD, or press **Drive with my webcam**: hold both hands up as if gripping a wheel and tilt it to steer, open your right hand to accelerate or your left hand to brake, and turn your head to look around. Holding on with both hands just rolls. The webcam needs an internet connection to load the hand and face tracker (MediaPipe), and the video stays on your computer.

To reverse, stop and keep braking. Accelerate to go forwards again.

The road is a fixed 13 m wide and follows the line the fastest car drove. The car's physics are simplified, not a model of a real car.

At the end of each sector you see your time and how far it is from the rival's real one. Your best lap is remembered in your browser.

The track, hills, pit lane and grid spots come from the race data. The buildings, trees, barriers and sign boards are made up. Las Vegas is at night, between walls, with the Sphere in roughly its real place.

The simulator's tyres (soft, medium and hard, with wear, temperature and pressure) are a simple made-up model. F1 does not publish real tyre pressures or temperatures.

### Race data

Race data comes from [OpenF1](https://openf1.org), licensed [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/), for non-commercial use. This is an unofficial fan project, not affiliated with Formula 1. `track_view.py` downloads the speed, gear, revs, pedal and DRS data for a driver the first time you watch them.

## Files

- `src/fetch_race.py` downloads one race from OpenF1 into `data/<session_key>/`.
- `src/check_race.py` prints a summary of a downloaded race and draws the track.
- `src/race_state.py` rebuilds the state of the race at any moment.
- `src/tower.py` shows that state as a timing tower in the terminal.
- `src/track_view.py` shows one car driving the track in the browser, using the page in `src/track_view.html`. Add `--driver NOR` to pick the driver.
- `src/build_site.py` builds the website in `docs/` from the simulator and the replay.
- `src/drive.py` makes the driving simulator, using the page in `src/drive.html`.

## License

The code is under the [PolyForm Noncommercial License 1.0.0](LICENSE.md): you can use, change and share it for free, but you can't sell it or use it commercially. The race data has its own license: everything in `data/`, and the track and race data built into the pages in `docs/`, comes from OpenF1 and stays under [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/), so it can't be used commercially.

# Digital-twin-car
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
python src/check_race.py 9987          # race summary, and saves a track map
python src/fetch_race.py               # download a race from OpenF1
```

To download a different race, pass its year and country, such as `python src/fetch_race.py --year 2024 --country Japan`. If a download stops partway, run the same command again and it skips the files already saved. Add `--force` to download everything again.

### Driving

`drive.py` puts you in the cockpit on the track from the race data, against the real fastest lap. Drive with the arrow keys or WASD, or press **Drive with my webcam**: hold both hands up as if on a wheel and tilt them to steer, close your fists to accelerate, open your hands to brake, and turn your head to look around. The webcam needs an internet connection to load the hand and face tracker (MediaPipe), and the video stays on your computer.

The road is a fixed 13 m wide and follows the line the fastest car drove. The car's physics are simplified, not a model of a real car.

## Files

- `src/fetch_race.py` downloads one race from OpenF1 into `data/<session_key>/`.
- `src/check_race.py` prints a summary of a downloaded race and draws the track.
- `src/race_state.py` rebuilds the state of the race at any moment.
- `src/tower.py` shows that state as a timing tower in the terminal.
- `src/track_view.py` shows one car driving the track in the browser, using the page in `src/track_view.html`. Add `--driver NOR` to pick the driver.
- `src/drive.py` makes the driving simulator, using the page in `src/drive.html`.

"""Build the website version of the simulator and the race replay into docs/.

  python src/build_site.py 9987 9858

The first race is the home page and the one in the replay. Each other race gets a page named after its track.
GitHub Pages serves docs/ from the main branch, so push it to update the site.
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

LINK, TRACKS = "<!--LINK-->", "<!--TRACKS-->"

p = argparse.ArgumentParser()
p.add_argument("session_keys", nargs="+")
p.add_argument("--driver", help="driver to show in the replay (default: the winner)")
a = p.parse_args()

here, docs = Path(__file__).parent, Path("docs")


races = []      # session key, track name, page
for key in a.session_keys:
    session = Path("data") / key / "session.json"
    if not session.exists():
        p.error(f"no race data in {session.parent}. Run from the repository root, and fetch the race first.")
    name = json.loads(session.read_text())[0]["circuit_short_name"]
    races.append((key, name, name.lower().replace(" ", "-") + ".html" if races else "index.html"))


def make(key: str, script: str, pattern: str, page: str, link: str, *options: str) -> None:
    subprocess.run([sys.executable, here / script, key, "--no-open", *options], check=True)
    newest = max((Path("data") / key).glob(pattern), key=lambda f: f.stat().st_mtime)
    links = " ".join(f"<b>{name}</b>" if to == page else f'<a href="{"./" if to == "index.html" else to}">{name}</a>'
                     for _, name, to in races)
    html = newest.read_text(encoding="utf-8").replace(LINK, link + "<br>")
    if len(races) > 1:
        html = html.replace(TRACKS, f'<p class="tracks">Track: {links}</p>')
    (docs / page).write_text(html, encoding="utf-8", newline="\n")


docs.mkdir(exist_ok=True)
(docs / ".nojekyll").touch()      # serve the files exactly as they are
first, home, _ = races[0]
for key, _, page in races:
    make(key, "drive.py", "drive.html", page, f'<a href="replay.html">Watch the real {home} race with live data</a>')
make(first, "track_view.py", "track_view_*.html", "replay.html", '<a href="./">Drive the track yourself</a>',
     *(["--driver", a.driver] if a.driver else []))
print(f"Website saved to {docs}")

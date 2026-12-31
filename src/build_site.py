"""Build the website version of the simulator and the race replay into docs/.

  python src/build_site.py 9987

GitHub Pages serves docs/ from the main branch, so push it to update the site.
"""
import argparse
import subprocess
import sys
from pathlib import Path

LINK = "<!--LINK-->"

p = argparse.ArgumentParser()
p.add_argument("session_key")
p.add_argument("--driver", help="driver to show in the replay (default: the winner)")
a = p.parse_args()

here, data, docs = Path(__file__).parent, Path("data") / a.session_key, Path("docs")


def make(script: str, pattern: str, page: str, link: str, *options: str) -> None:
    subprocess.run([sys.executable, here / script, a.session_key, "--no-open", *options], check=True)
    newest = max(data.glob(pattern), key=lambda f: f.stat().st_mtime)
    html = newest.read_text(encoding="utf-8")
    (docs / page).write_text(html.replace(LINK, link + "<br>"), encoding="utf-8", newline="\n")


if not (data / "session.json").exists():
    p.error(f"no race data in {data}. Run from the repository root, and fetch the race first.")
docs.mkdir(exist_ok=True)
(docs / ".nojekyll").touch()      # serve the files exactly as they are
make("drive.py", "drive.html", "index.html", '<a href="replay.html">Watch the real race with live data</a>')
make("track_view.py", "track_view_*.html", "replay.html", '<a href="./">Drive the track yourself</a>',
     *(["--driver", a.driver] if a.driver else []))
print(f"Website saved to {docs}")

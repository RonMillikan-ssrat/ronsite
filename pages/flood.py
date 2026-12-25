"""The flood section's "Latest run": the pictures of the newest scenes, and their captions.

`manage.py fetch_flood_run` copies the pictures from the flood project into the repository and
describes them in LATEST. The page is built from that file, so what is published is exactly what
was merged. Captions are made here from the run's own scores; only `place` is written by hand.
"""
import json
from datetime import datetime
from pathlib import Path

LATEST = Path(__file__).resolve().parent / "data" / "flood_latest.json"
IMAGE_DIR = "pages/img/flood/latest"  # under pages/static/


def day(iso):
    """2026-09-04T22:02:28Z -> 4 September 2026 (the date is UTC, as in the scene's name)."""
    t = datetime.fromisoformat(iso)
    return f"{t.day} {t:%B %Y}"


def percent(share):
    """0.0169 -> 1.7%. Never rounds something to nothing."""
    p = 100 * share
    if p == 0:
        return "0%"
    if p < 0.1:
        return "less than 0.1%"
    return f"{p:.1f}%" if p < 10 else f"{p:.0f}%"


def position(lat, lon):
    return (f"{abs(lat):.1f}° {'N' if lat >= 0 else 'S'}, "
            f"{abs(lon):.1f}° {'E' if lon >= 0 else 'W'}")


def result(scene):
    """What the model did in this scene, in a sentence or two."""
    marked, found, wrong = scene["water_frac"], scene["recall"], scene["false_water_rate"]
    text = ("The model marked no water" if marked == 0
            else f"The model marked {percent(marked)} of the scene as water")
    if marked == 0 and found is not None:
        text += ", although there is known permanent water here."
    elif found is not None:
        text += f" and found {percent(found)} of the known permanent water."
    elif wrong is not None:  # scored, but there is hardly any water to find
        text += ". There is almost no known permanent water here."
    else:
        text += "."
    if wrong is not None and wrong >= 0.01:
        text += f" It also marked {percent(wrong)} of the land that is normally dry."
    return text


def latest():
    """The template's view of LATEST; None if there is nothing to show."""
    if not LATEST.exists():
        return None
    run = json.loads(LATEST.read_text(encoding="utf-8"))
    if not run["scenes"]:
        return None
    scenes = [
        {
            **s,
            "title": s["place"] or f"Scene of {day(s['acquired'])}",
            "date": day(s["acquired"]),
            "position": position(s["lat"], s["lon"]),
            "map_url": f"https://www.openstreetmap.org/?mlat={s['lat']}&mlon={s['lon']}#map=8/{s['lat']}/{s['lon']}",
            "result": result(s),
            "water_alt": ("The same image. The model marks no water, so nothing is blue."
                          if s["water_frac"] == 0
                          else "The same image with the model's water shown in blue."),
        }
        for s in run["scenes"]
    ]
    return {**run, "date": day(run["finished"]), "scenes": scenes}

"""Copy the newest flood run's pictures into the site: `manage.py fetch_flood_run`.

Reads the flood project's public status.json, downloads the radar and water picture of each
scene that has them, and writes pages/data/flood_latest.json. Changes nothing if the site
already has these scenes from this model, so a run without new scenes is not news.

.github/workflows/flood-images.yml runs this and opens a pull request with the result.
"""
import json
import re
from pathlib import Path
from urllib.parse import urljoin
from urllib.request import urlopen

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from pages import flood

SOURCE = "https://floodintel-status-423360723965.s3.amazonaws.com/status.json"
MAX_SCENES = 3
MAX_BYTES = 5_000_000  # of one picture; they are about 0.3 MB

SCENE = re.compile(r"ICEYE_([A-Z0-9]+)_(\d{8})T\d{6}Z_[A-Za-z0-9_]+")
RUN_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}")


def get(url):
    with urlopen(url, timeout=60) as r:
        return r.read(MAX_BYTES + 1)


def picture(url):
    data = get(url)
    if len(data) > MAX_BYTES:
        raise CommandError(f"{url}: larger than {MAX_BYTES} bytes")
    if data[:4] != b"RIFF" or data[8:12] != b"WEBP":
        raise CommandError(f"{url}: not a WebP image")
    return data


def number(value):
    return None if value is None else float(value)


def describe(scene):
    """The entry of one scene in flood_latest.json, from its entry in status.json."""
    m = SCENE.fullmatch(scene["scene"])
    if not m:
        raise CommandError(f"unexpected scene name {scene['scene']!r}")
    stem = f"{flood.IMAGE_DIR}/{m[1]}-{m[2]}".lower()
    pictures, accuracy = scene["pictures"], scene.get("accuracy") or {}
    return {
        "scene": scene["scene"],
        "place": "",
        "acquired": scene["acquired"],
        "lat": float(pictures["lat"]),
        "lon": float(pictures["lon"]),
        "water_frac": float(scene["water_frac_unet"]),
        "recall": number(accuracy.get("recall")),
        "false_water_rate": number(accuracy.get("false_water_rate")),
        "radar": f"{stem}-radar.webp",
        "water": f"{stem}-water.webp",
        "width": int(pictures["width"]),
        "height": int(pictures["height"]),
    }


class Command(BaseCommand):
    help = "Copy the newest flood run's pictures into the site."

    def add_arguments(self, parser):
        parser.add_argument("--source", default=SOURCE, help="URL of status.json")

    def handle(self, *args, source, **options):
        status = json.loads(get(source))
        chosen = [s for s in status["scenes"] if s.get("pictures")][:MAX_SCENES]
        if not chosen:
            self.stdout.write("The last run has no pictures. Nothing changed.")
            return
        run_id = status["last_run"]["run_id"]
        if not RUN_ID.fullmatch(run_id):
            raise CommandError(f"unexpected run id {run_id!r}")
        old = json.loads(flood.LATEST.read_text(encoding="utf-8")) if flood.LATEST.exists() else {}
        model = status["model"]
        new = {
            "run_id": run_id,
            "finished": status["last_run"]["finished"],
            "model_version": str(model.get("version") or model.get("resolved", "")),
            "scenes": [describe(s) for s in chosen],
        }

        def key(run):
            return run.get("model_version"), [s["scene"] for s in run.get("scenes", [])]

        if key(new) == key(old):
            self.stdout.write(f"Run {run_id} has no new scenes. Nothing changed.")
            return
        places = {s["scene"]: s["place"] for s in old.get("scenes", [])}
        files = {}
        for entry, s in zip(new["scenes"], chosen):
            entry["place"] = places.get(entry["scene"], "")
            for kind in ("radar", "water"):
                files[entry[kind]] = picture(urljoin(source, s["pictures"][kind]))

        # everything is here and checked: now replace the old ones
        static = Path(settings.BASE_DIR, "pages", "static")
        folder = static / flood.IMAGE_DIR
        folder.mkdir(parents=True, exist_ok=True)
        for path in folder.glob("*.webp"):
            path.unlink()
        for name, data in files.items():
            (static / name).write_bytes(data)
        flood.LATEST.write_text(json.dumps(new, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        self.stdout.write(f"Run {run_id}: {len(chosen)} scenes copied.")

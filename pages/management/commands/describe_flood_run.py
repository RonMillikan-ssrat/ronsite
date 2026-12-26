"""The text of the pull request for a flood run's pictures (.github/workflows/flood-images.yml)."""
from urllib.parse import quote

from django.core.management.base import BaseCommand

from pages import flood


class Command(BaseCommand):
    help = "Print a pull request description of the pictures in pages/data/flood_latest.json."

    def add_arguments(self, parser):
        parser.add_argument("repository", help="owner/name")
        parser.add_argument("branch")

    def handle(self, *args, repository, branch, **options):
        run = flood.latest()
        raw = f"https://raw.githubusercontent.com/{repository}/{quote(branch)}/pages/static"
        edit = f"https://github.com/{repository}/edit/{quote(branch)}/pages/data/flood_latest.json"
        out = [
            f"Pictures of the newest scenes from run `{run['run_id']}` ({run['date']}, "
            f"model version {run['model_version']}). **Merging this publishes them** on the "
            "flood mapping page. Closing it leaves the site as it is.",
            "",
            "| Radar | Model's water | Caption |",
            "|---|---|---|",
        ]
        for s in run["scenes"]:
            out.append(
                f'| <img src="{raw}/{s["radar"]}" width="300"> '
                f'| <img src="{raw}/{s["water"]}" width="300"> '
                f'| **{s["title"]}.** {s["result"]} {s["date"]}, [{s["position"]}]({s["map_url"]}) |'
            )
        out += [
            "",
            f"To name a place in a caption, fill in `place` in [flood_latest.json]({edit}) "
            "on this branch before merging.",
        ]
        self.stdout.write("\n".join(out))

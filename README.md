# ronsite — personal site for 17.six-mev.com

A Django project with a multi-page site. Every page has a three-column layout.
Content lives in the database and you edit it in the Django admin. GitHub Pages
can't run Python, so [django-distill](https://github.com/meeb/django-distill)
exports the site to plain HTML, and a GitHub Action publishes that HTML.

```
 edit in /admin/  ──make save──▶  pages/fixtures/content.json  ──git push──▶  GitHub Action
                                                                              migrate + loaddata
                                                                              distill-local → public/
                                                                              deploy to Pages → 17.six-mev.com
```

## Quick start (Ubuntu)

```bash
python3 -m venv .venv && source .venv/bin/activate
make setup                        # install deps, create db.sqlite3, load content.json
python manage.py createsuperuser  # one time, for the admin
make run                          # http://127.0.0.1:8000  and  /admin/
```

## Editing content

| What | Where |
|---|---|
| Add/rename/reorder pages | Admin → Pages (`nav_order`, `show_in_nav`) |
| Text in the columns | Admin → Page → Blocks inline: pick `column` (left/center/right) and `order` |
| Text formatting | Markdown in `intro` and `body` (lists, **bold**, links, tables) |
| Save edits so they deploy | `make save` → writes `pages/fixtures/content.json`, then commit + push |

`db.sqlite3` is git-ignored on purpose. **`content.json` is the real source of truth**, and
the Action rebuilds the database from it on every deploy. If you skip `make save`,
your admin edits stay on your machine only.

You can also edit `content.json` by hand and run `make reset` to reload it.

## Project layout

| Path | Purpose |
|---|---|
| `ronsite/settings.py` | Settings, plus `SITE_NAME`, `SITE_TAGLINE`, `GITHUB_URL` at the bottom |
| `pages/models.py` | `Page` (one per URL) and `Block` (a card in a column) |
| `pages/views.py` | Groups a page's blocks into left/center/right and renders them |
| `pages/urls.py` | `distill_path` routes: `/`, `/<slug>/`, `/<parent>/<slug>/`, `/404.html` |
| `pages/templates/pages/` | `base.html` (header/nav/footer), `page.html` (3 columns), `_block.html` (card), `_menu.html` (project list) |
| `pages/templatetags/assets.py` | `{% asset %}`: use it instead of `{% static %}`, so browsers never pair a new page with an old CSS or JS file |
| `pages/templates/pages/features/` | Full-width sections a page can turn on with its `feature` field, such as `flood.html` |
| `pages/static/pages/js/flood.js` | Fills the flood section with live status, and drives its image sliders |
| `pages/static/pages/css/site.css` | All styling. Colors are at the top, column widths are in `.columns` |
| `pages/fixtures/content.json` | Site content |
| `.github/workflows/deploy.yml` | Build + publish to GitHub Pages |

### The three columns

`page.html` loops over `columns`, a list built in `views._render_page`:
`[("left", [...blocks]), ("center", [...]), ("right", [...])]`.
The CSS grid in `.columns` sets the widths (`1fr 1.4fr 1fr`). Below 960px the layout
switches to two columns with the center column on top. Below 620px it's one column.

### The project menu

The Projects page lists every page whose `parent` is Projects: its image, title, `intro` and a
"Tools:" line from `tools` (left out when `tools` is empty), in `nav_order`. Each row links to that page, at `/projects/<slug>/`.

**To add a project:** Admin → Pages → Add page. Choose Projects as the `parent`, write a short
`intro`, and add blocks for the details. For the picture, copy a file into
`pages/static/pages/img/site/` and fill in `image` (e.g. `site/segyscope.webp`) and `image_alt`.
A project without an image is shown as text only. Then `make save`, commit and push.

The menu crops images to fit the row; the project's page shows the whole image. For a chart or
diagram, set `image_fit` to "Show whole image" so the menu shows it uncropped.

### The flood mapping section

The page `/projects/flood-mapping/` has `feature = flood`, which adds `features/flood.html` above the columns.
The figures are read in the visitor's browser from the flood project's public `status.json`,
so they update after each mapping run without a deploy. The pictures are files in
`pages/static/pages/img/flood/`, made from ICEYE open data (CC BY 4.0, so keep the credit line).

**Latest run** shows the newest scenes of the last mapping run. The *Flood run images* workflow
(`.github/workflows/flood-images.yml`) checks `status.json` every 6 hours, or at once from
Actions → Flood run images → Run workflow. If there are new scenes, it opens a pull request with
their pictures. Merging it publishes them; closing it leaves the site as it is.

| Part | What it does |
|---|---|
| `manage.py fetch_flood_run` | Copies the pictures to `img/flood/latest/` and writes `pages/data/flood_latest.json` |
| `pages/data/flood_latest.json` | What the section shows. `place` is the one field to fill in by hand; the date stands in for it |
| `pages/flood.py` | Writes the captions from the run's scores |

The other pictures on the page, and the one on the Projects menu, are fixed examples mapped by the
current model. `/projects/flood-mapping/progress/` (`flood_progress.html`) compares the models:
`img/flood/progress.webp`, and the first model's pictures in `img/flood/first-model/`. After a change of
model, remake the fixed examples and the comparison, and check their captions.

It needs one setting, once: Settings → Actions → General → Workflow permissions → **Allow GitHub
Actions to create and approve pull requests**.

### Adding a page with custom logic

1. Write a view in `pages/views.py` (or a new app).
2. Add a `distill_path(...)` for it in `pages/urls.py`. If it takes parameters, give it a
   `distill_func` that yields them. Otherwise distill can't know which URLs to export.
3. Plain Django features that need a live server (forms that POST, logins, search)
   won't work on GitHub Pages. For those, see *Running it live* below.

## Images

Images are ordinary Django **static files**: they sit in the repo, get copied into the
export by `collectstatic`, and are served by GitHub Pages like the CSS.

```
pages/static/pages/img/
├── site/      ← your general images (headshot, photos, diagrams)
└── flood/     ← images used by the flood mapping section
```

**Put an image on a card**

1. Copy the file into `pages/static/pages/img/site/` (use `.webp` or `.jpg`, roughly
   1200–2000 px wide, and lowercase names with no spaces, e.g. `chevron-seismic.jpg`).
2. In the admin, open the page and edit the block. Fill in:

   | Field | Example |
   |---|---|
   | Image | `site/chevron-seismic.jpg` (path under `pages/static/pages/img/`) |
   | Image alt | What the picture shows, in one sentence (required) |
   | Image caption | Optional text under the image |

   Saving checks that the file exists and that alt text is filled in. A preview appears
   after you save.
3. `make save`, then commit **both** the image file and `content.json`, and push.

**An image inside Markdown text** (in a block body or page intro):

```markdown
![Velocity model from a 2D line](/static/pages/img/site/velocity-model.jpg)
```

Card images get `?v=<content hash>` added to their address (the `{% asset %}` tag), so a
replaced file is never shown from a browser's old cache. Images in Markdown don't, so give
a replaced Markdown image a new file name.

Why not Django's `ImageField` and uploads (`MEDIA_ROOT`)? Uploaded files live outside the
repo, and the static export to GitHub Pages doesn't include them. Static files keep
everything in git and work the same locally and on the live site.

## Deploying to GitHub Pages

Only one repo can own the custom domain at a time. Your Hugo site in
`RonMillikan-ssrat.github.io` currently owns it, so pick one of these:

- **Replace the Hugo site:** move the Hugo files out of that repo (or keep them on a
  branch), copy this project in, and push to `main`.
- **Use a new repo** (for example `ronsite`): push this project there. Then remove the
  custom domain from the Hugo repo's Pages settings and add it to the new repo's.

In either repo: **Settings → Pages → Build and deployment → Source: GitHub Actions**,
and set **Custom domain = 17.six-mev.com**. DNS: in Hostinger, the `six-mev.com` zone has a
CNAME record `17` → `ronmillikan-ssrat.github.io`.

Preview the exported site locally with `make preview`, then open http://127.0.0.1:8001.

## Second domain (mirror)

The site is published twice from one build:

| Domain | Served by | How it gets there |
|---|---|---|
| `17.six-mev.com` (main) | this repo's Pages | `deploy` job (`actions/deploy-pages`) |
| `17.6mev.dev` (mirror) | `RonMillikan-ssrat/ronsite-mirror` Pages | build job's "Publish the same site to the mirror repo" step: force-pushes `public/` with a different `CNAME` |

Every page carries `<link rel="canonical" href="https://17.six-mev.com/...">`, so search
engines treat the mirror as a copy of the main site instead of a competing duplicate.

To change either domain or the mirror repo, edit `MIRROR_REPO` / `MIRROR_DOMAIN` at the top
of `deploy.yml` (main domain: `SITE_DOMAIN` in `settings.py` plus the `echo ... > public/CNAME`
line).

**One-time setup**

```bash
# 1. Empty mirror repo (public — free Pages needs that)
gh repo create RonMillikan-ssrat/ronsite-mirror --public

# 2. A key that can write to the mirror repo and nothing else
ssh-keygen -t ed25519 -N "" -C "ronsite mirror deploy" -f /tmp/mirror_key
gh repo deploy-key add /tmp/mirror_key.pub -R RonMillikan-ssrat/ronsite-mirror --allow-write -t "ronsite deploy"
gh secret set MIRROR_DEPLOY_KEY -R RonMillikan-ssrat/ronsite < /tmp/mirror_key
rm /tmp/mirror_key /tmp/mirror_key.pub

# 3. First push to the mirror
gh workflow run deploy.yml -R RonMillikan-ssrat/ronsite

# 4. Turn on Pages for the mirror: deploy from branch main, root folder, with the domain
gh api -X POST repos/RonMillikan-ssrat/ronsite-mirror/pages -f "source[branch]=main" -f "source[path]=/"
gh api -X PUT  repos/RonMillikan-ssrat/ronsite-mirror/pages -f cname=17.6mev.dev
```

DNS: in the `6mev.dev` zone, a `CNAME` record named `17` → `ronmillikan-ssrat.github.io`.
`.dev` domains are HTTPS-only in every browser, so the mirror won't load until GitHub has
issued its certificate (Pages settings → Enforce HTTPS available).
Until the `MIRROR_DEPLOY_KEY` secret exists, the mirror step is skipped.

## Running it live (optional, later)

To run Django as a live server, so forms and search work, you need hosting that runs Python.
Hostinger's VPS plans do. Typical setup: `gunicorn ronsite.wsgi`
behind nginx, with `DJANGO_DEBUG=0`, a real `DJANGO_SECRET_KEY`, and
`DJANGO_ALLOWED_HOSTS=17.six-mev.com`. Run `collectstatic` and have nginx serve
`staticfiles/` at `/static/`. Then point the Hostinger DNS A record at the VPS instead of
GitHub.

## Tests

`make test` checks that every page renders, all three columns are present, unknown
slugs return 404, and Markdown renders. The deploy Action runs the tests before publishing.

# Shortcuts. Run `make help` to list them.
PY ?= python

help:
	@echo "make setup    - install deps, create db, load content"
	@echo "make run      - dev server at http://127.0.0.1:8000 (admin at /admin/)"
	@echo "make save     - write your admin edits back to pages/fixtures/content.json"
	@echo "make reset    - wipe db and reload content.json"
	@echo "make build    - export static site to ./public"
	@echo "make preview  - serve ./public at http://127.0.0.1:8001"
	@echo "make test     - run tests"

setup:
	$(PY) -m pip install -r requirements.txt
	$(PY) manage.py migrate
	$(PY) manage.py loaddata content

run:
	$(PY) manage.py runserver

save:
	$(PY) manage.py dumpdata pages --indent 2 -o pages/fixtures/content.json
	@echo "Saved. Commit pages/fixtures/content.json and push to publish."

reset:
	rm -f db.sqlite3
	$(PY) manage.py migrate
	$(PY) manage.py loaddata content

build:
	$(PY) manage.py distill-local public --force --collectstatic

preview: build
	$(PY) -m http.server 8001 -d public

test:
	$(PY) manage.py test

.PHONY: help setup run save reset build preview test

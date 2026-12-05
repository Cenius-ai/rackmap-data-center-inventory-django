# Installing Rackmap

Rackmap is one Django service backed by one SQLite file. There is no database
server, cache, message broker, container runtime or Node build step.

## Prerequisites

| Requirement | Why | Check |
| --- | --- | --- |
| Python 3.11 or newer | runs Django 5.2 | `python3 --version` |
| pip | installs the single dependency | `python3 -m pip --version` |
| A writable project directory | `db.sqlite3` is created next to `manage.py` | — |

Nothing else is installed system-wide: Rackmap's only dependency is Django, and
the script never calls `sudo`, `apt`, `brew` or any system package manager.

## 1. Install dependencies and demo data

```bash
sh install.sh
```

That one script does, in order:

1. `pip install --upgrade pip setuptools wheel`
2. `pip install -r requirements.txt`
3. `python3 manage.py migrate --noinput` — creates the SQLite schema
4. `python3 manage.py seed_demo` — demo user + three-site inventory (idempotent)
5. an import self-check

It exits when it is done and never starts the server. It is safe to re-run.

## 2. Load the demo inventory (only if you skipped install.sh)

```bash
python3 manage.py migrate
python3 manage.py seed_demo            # add --flush to clear inventory first
```

The seed is idempotent: running it twice does not duplicate rows. `runserver`
also performs this step automatically on a fresh clone whose database is missing
or empty.

## 3. Run in development

```bash
python3 manage.py runserver 0.0.0.0:8000
```

Open <http://127.0.0.1:8000> and sign in with **cenius@cenius.ai / cenius**.
To use another port, pass it explicitly — Rackmap itself never hardcodes one.

## 4. Run the tests

```bash
pytest -q                       # pytest + pytest-django (declared in requirements.txt)
python3 manage.py test inventory   # the same suite through Django's runner
```

## Optional configuration

Copy `.env.example` to `.env` and export it before starting if you want to
override the defaults (`DEBUG`, `SECRET_KEY`, `ALLOWED_HOSTS`, `DATABASE_URL`,
login-throttle limits). Rackmap does not read `.env` automatically:

```bash
set -a; . ./.env; set +a
python3 manage.py runserver 0.0.0.0:8000
```

Without any environment at all, the app still boots: every secret and URL has an
in-code development default, and the datastore defaults to a relative
`db.sqlite3`.

## Resetting

```bash
rm db.sqlite3                             # drop everything
python3 manage.py migrate
python3 manage.py seed_demo
```

## Troubleshooting

| Symptom | Fix |
| --- | --- |
| `ModuleNotFoundError: No module named 'django'` | `python3 -m pip install -r requirements.txt` |
| `That port is already in use` | another server is running; stop it or pass another port |
| Login bounces back to `/login/` | make sure cookies are enabled; Rackmap never sets `Secure` cookies, so a plain-HTTP localhost preview works |
| Empty dashboard | `python3 manage.py seed_demo` |

# Ilm Capstone (A+ copy) — Phase 1 + Phase 2

This repository packages the Ilm capstone project as two clear deliverables:

- `phase1/` — the Phase 1 static front end (HTML, CSS, JavaScript). No backend.
- `phase2/` — the Phase 2 complete Django application (front end served by Django + backend + database).

The working website behaviour is the same as the original project. This is a polished A+ copy (shared `styles.css`, client-side form validation in Phase 2, small consistency fixes). The original local project folders were not changed.

## Project idea

**Free Learning Platform (SDG 4 — Quality Education).** A learner can browse courses, open lessons, take a quiz, and track progress. Staff can manage courses and (in Phase 2) generate quiz/final-exam questions from an uploaded course file.

## How to run

### Phase 1 (static)
Open `phase1/index.html` directly in a browser, or run a small local server:

```bash
cd phase1
python -m http.server 5501
```
Then open http://localhost:5501/index.html

### Phase 2 (Django)
Requires Python 3.11+.

```bash
cd phase2
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed
python manage.py runserver
```
Open http://127.0.0.1:8000/

Demo accounts (created by `seed`): learner `nour@example.com` / `Learn1234`, staff `staff@ilm.test` / `Staff1234`.

## What the Python files in Phase 2 are for

Phase 2 uses Django (a Python web framework). Each Python file has a specific job:

| File | What it does |
| --- | --- |
| `manage.py` | Django's command entry point. You run it for every project command (`runserver`, `migrate`, `test`, `seed`, `createsuperuser`, etc.). |
| `requirements.txt` | The list of Python packages the project needs (Django, gunicorn, pypdf, python-docx) so anyone can install the same dependencies with `pip install -r requirements.txt`. |
| `config/settings.py` | Project settings: installed apps, database (SQLite), templates/static paths, security settings, login URLs, and AI provider configuration. |
| `config/urls.py` | The main URL map. It connects a URL path (like `/admin/`, `/courses/`) to the right app. |
| `config/views.py` | Small project-level views, such as the custom 404 page handler. |
| `config/wsgi.py` / `config/asgi.py` | Entry points for deploying the app to a real web server (WSGI for Gunicorn/NGINX, ASGI for async servers). |
| `config/__init__.py` | Marks the `config` folder as a Python package. (Same for other `__init__.py` files.) |
| `catalog/models.py` | The database structure for the catalog: `Course`, `Lesson`, `Question`, `Choice`, `GeneratedSet` (tables/fields/relations). |
| `catalog/views.py` | The catalog pages and actions: home, course list with search/filter, course detail, enroll, toggle lesson, submit quiz/final exam. |
| `catalog/urls.py` | URL routes for the catalog pages/actions. |
| `catalog/admin.py` | Registers catalog models in the Django admin so staff can browse/edit data at `/admin/`. |
| `catalog/apps.py` | Django app configuration for the `catalog` app. |
| `catalog/tests.py` | Automated tests for catalog models, search/filter, enroll, lessons, quiz scoring, permissions. |
| `catalog/test_generation.py` | Automated tests for file extraction and AI question generation (mocked, no real API key/network needed). |
| `catalog/migrations/0001_initial.py` | A migration: Django's recorded instruction that creates the catalog database tables. |
| `catalog/migrations/0002_...py` | A later migration that updates the catalog schema (generated question sets / question kinds). |
| `catalog/management/commands/seed.py` | A custom command (`python manage.py seed`) that loads the 6 demo courses, lessons, quizzes, and demo accounts into the database. |
| `catalog/services/extraction.py` | Reads an uploaded course file (PDF/DOCX/TXT/MD) and extracts/splits text into sections (used by AI question generation). |
| `catalog/services/generation.py` | Talks to the configured AI provider to generate quiz/final-exam questions from the extracted text, and validates the result. |
| `accounts/models.py` | Database structure for users' learning data: `Profile` (role + weekly goal), `Enrollment`, `LessonProgress`, `QuizAttempt`. |
| `accounts/views.py` | Account and staff pages: sign up, sign in, sign out, dashboard, staff course create/edit/delete, AI generation upload/review/publish. |
| `accounts/forms.py` | Server-side form definitions and validation (sign up rules, sign in, course form). |
| `accounts/urls.py` | URL routes for account/staff pages. |
| `accounts/admin.py` | Registers account models in Django admin. |
| `accounts/signals.py` | Automatically creates a `Profile` when a new `User` is created. |
| `accounts/apps.py` | Django app configuration for the `accounts` app (also loads signals). |
| `accounts/tests.py` | Automated tests for sign up, login, roles/permissions, staff CRUD, and the custom 404. |
| `accounts/migrations/*.py` | Migrations that create/update the accounts database tables. |

Notes: `__pycache__/` folders and `.pyc` files are Python's automatic bytecode cache (not written by hand, not needed in the repo). `.venv/` is a local virtual environment (also not committed). `db.sqlite3` is the local database file (recreated by `migrate` + `seed`).

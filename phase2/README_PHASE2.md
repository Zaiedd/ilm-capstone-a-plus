# Phase 2 — Complete Project (Ilm, Django)

This folder is the Phase 2 deliverable: the Ilm platform as a working Django application. It keeps the Phase 1 visual design and replaces browser-only behaviour with a real backend.

## What was added on top of Phase 1

- Django project with **2 apps**: `catalog` and `accounts`.
- **8 models** with relationships (visible in Django admin): `Course`, `Lesson`, `Question`, `Choice`, `GeneratedSet`, `Profile`, `Enrollment`, `LessonProgress`, `QuizAttempt`.
- **CRUD** for the main data: staff create/edit/delete courses; learners enroll, toggle lesson progress, and submit quiz/final-exam attempts.
- **Sign up / log in / log out** with Django auth.
- **Two roles** (`learner`, `staff`) — `/manage/...` pages are staff-only.
- **Server-side form validation** (sign up, sign in, course form) plus client-side JS validation on sign up/sign in.
- **Shared base template** (`templates/base.html`) and **one shared stylesheet** (`static/css/styles.css`).
- **Server-side search/filter/sort** on the catalog (`?q=&category=&level=&sort=`).
- **Custom 404** page.
- **Automated tests** (models, search, enroll/progress, quiz scoring, auth, roles, staff CRUD, 404, extraction/AI generation mocked).
- Bonus-ready: NGINX/Gunicorn deployment note in the root README.

## How to run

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

Demo accounts: learner `nour@example.com` / `Learn1234` — staff `staff@ilm.test` / `Staff1234`.

## The Python files (what each one is for)

Django is a Python web framework, so the backend is Python. A quick map:

- `manage.py` — command entry point (`runserver`, `migrate`, `test`, `seed`, ...).
- `requirements.txt` — Python packages to install.
- `config/settings.py` — settings (apps, DB, templates/static, auth, AI config).
- `config/urls.py` — main URL routing; `config/views.py` — custom 404; `config/wsgi.py`/`asgi.py` — deployment entry points.
- `catalog/models.py` — Course/Lesson/Question/Choice/GeneratedSet tables.
- `catalog/views.py` + `catalog/urls.py` — catalog pages, search/filter, enroll, lesson toggle, quiz/Exam submit.
- `catalog/admin.py` — admin registration; `catalog/tests.py` / `catalog/test_generation.py` — automated tests.
- `catalog/management/commands/seed.py` — loads demo data (`python manage.py seed`).
- `catalog/services/extraction.py` & `generation.py` — read an uploaded course file and generate quiz/exam questions with an AI provider.
- `accounts/models.py` — Profile/Enrollment/LessonProgress/QuizAttempt.
- `accounts/views.py` + `accounts/forms.py` + `accounts/urls.py` — sign up/in/out, dashboard, staff CRUD, AI generate/review/publish.
- `accounts/signals.py` — auto-create a Profile for each new user.
- `accounts/tests.py` — auth/role/CRUD/404 tests.
- `*/migrations/*.py` — database schema change records applied by `migrate`.
- `__init__.py` — marks a folder as a Python package. `__pycache__`/`.pyc` are automatic cache (ignored).

## Diagrams to include in the submission

Put exported images in `docs/` (see `docs/DIAGRAMS.md`): use-case diagram, one written use case, flowchart, ER diagram, architecture diagram (Browser -> DNS -> NGINX -> Django -> SQLite -> response).

## Test cases (10+)

| # | Case | Steps | Expected | Result |
| --- | --- | --- | --- | --- |
| 1 | Catalog search | `/courses/?q=python` | Only the Python course, count 1 | Pass |
| 2 | Empty search | `/courses/?q=zzzz` | "No courses match..." empty state | Pass |
| 3 | Filters | `?category=programming` / `?level=beginner` | Only matching courses | Pass |
| 4 | Unpublished hidden | set `is_published=False` | Not listed, detail 404 | Pass |
| 5 | Enrol once | POST enroll twice | One enrollment row, learners +1 once | Pass |
| 6 | Lesson toggle | POST toggle, POST again | Progress added then removed | Pass |
| 7 | Quiz scoring | submit 1 correct + 1 wrong | Attempt saved 1/2 (50%) | Pass |
| 8 | No GET mutation | GET toggle URL | 405, no progress created | Pass |
| 9 | Sign up valid | submit valid form | user+profile created, logged in | Pass |
| 10 | Sign up invalid | bad email/goal/password/mismatch | clear per-field errors, no user | Pass |
| 11 | Duplicate email | sign up same email twice | rejected, still one user | Pass |
| 12 | Login/logout | POST credentials then logout | redirected, session cleared | Pass |
| 13 | Role block | learner opens `/manage/courses/new/` | redirected with staff-only message | Pass |
| 14 | Anonymous block | signed out opens manage URL | redirected to login with `next` | Pass |
| 15 | Staff CRUD | create/edit/delete a course | DB matches each step | Pass |
| 16 | Custom 404 | request missing URL (DEBUG=False) | custom 404 page renders | Pass |

(These mirror the automated tests in `catalog/tests.py` and `accounts/tests.py`.)

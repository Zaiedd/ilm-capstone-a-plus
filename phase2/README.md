# Ilm - Phase 2 (Django back end) - A+ copy

This folder is an A+ polished copy of the original `ilm-platform` project. It keeps the same site behaviour, routes, data model, and features, and adds the rubric-facing polish: a shared `static/css/styles.css` (also kept as `app.css`), client-side JavaScript validation for the sign-up and sign-in forms, and a few small accessibility/consistency fixes. The original project remains unchanged.


Ilm is a free learning platform built around **UN Sustainable Development Goal 4: quality education for everyone**. Phase 1 was the static front end; Phase 2 keeps that design and turns it into a working application: real accounts, a database, courses, lessons, quizzes, saved progress and a staff area. Staff can also upload a course file and let an AI model draft a quick quiz and a final exam, review the result, and publish it.

The stack is **Django 5.2 + SQLite**, with server-rendered templates and one shared stylesheet. Course content is fictional sample data.

## Quick start

Requires Python 3.11 or newer. Run every command from this `ilm-platform` folder.

```bash
cd ilm-platform

python -m venv .venv

# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
python manage.py migrate
python manage.py seed
python manage.py runserver
```

Open <http://127.0.0.1:8000/>.

AI question generation needs one provider key. Put it in a `.env` file next to `manage.py` (it is git-ignored):

```bash
AI_PROVIDER=nvidia          # or gemini
NVIDIA_API_KEY=...          # when AI_PROVIDER=nvidia
# GEMINI_API_KEY=...        # when AI_PROVIDER=gemini
```

Everything else works without a key; only the "Generate questions from a file" page needs one.

`seed` creates the six demo courses, their lessons and quizzes, two demo accounts and some sample progress. Re-run it any time; use `python manage.py seed --reset` to rebuild lessons and quizzes and clear the demo learners' progress.

## Demo accounts

| Role | Email (username) | Password | Can do |
| --- | --- | --- | --- |
| Learner | `nour@example.com` | `Learn1234` | Browse, enrol, tick lessons, take quizzes, see progress |
| Staff | `staff@ilm.test` | `Staff1234` | Everything a learner can do, plus create, edit and delete courses, and open Django admin |

The staff account is also a Django superuser, so <http://127.0.0.1:8000/admin/> works with the same credentials. To make your own admin account instead:

```bash
python manage.py createsuperuser
```

## Try the two roles in three minutes

1. Open **Courses**, search for `python`, and clear the filters.
2. Open **Python for Absolute Beginners** and press **Enroll now â€” free**.
3. Tick a lesson: the progress bar and the completed count change on the server.
4. Answer the quiz and press **Submit answers**. The score is saved and your best score is shown.
5. Open **My learning** to see overall progress and the score table.
6. Sign out, then sign in as the staff account. **New course** appears in the navigation.
7. Open <http://127.0.0.1:8000/manage/courses/new/>, create a course, edit it, then delete it.
8. While signed in as the learner, open that same `/manage/courses/new/` URL: you are sent back to the dashboard with a clear "staff accounts only" message.

## What is implemented

| Requirement | Where it lives |
| --- | --- |
| Django project with 2+ apps | `catalog` (courses, lessons, quizzes) and `accounts` (profiles, enrolment, progress, attempts) |
| 3+ models with relationships, visible in admin | `Course`, `Lesson`, `Question`, `Choice`, `Profile`, `Enrollment`, `LessonProgress`, `QuizAttempt`; inlines on the Course and Enrollment admin pages |
| Create, read, update, delete | Staff CRUD for courses; learners create an enrolment, toggle lesson progress and record quiz attempts |
| Sign up, log in, log out | `accounts/forms.py` and `accounts/views.py`, using Django's auth system |
| Two roles with restricted pages | `Profile.role` (`learner` / `staff`), `staff_required`, and the `/manage/...` pages |
| Server-side form checks | `SignUpForm`, `SignInForm`, `CourseForm`, model constraints and unique constraints |
| Shared base template and static files | `templates/base.html`, `static/css/app.css`, `static/js/app.js`, `static/images/` |
| Server-side search or filter | `/courses/?q=...&category=...&level=...&sort=...` in `catalog/views.py` |
| Custom 404 page | `templates/404.html` and `config/views.py` |
| AI quiz and final exam from an uploaded course file | `/manage/courses/<slug>/generate/`, `catalog/services/`, review and publish flow |
| Table of 10 test cases | The test table below, plus 22 automated tests |
| Bonus: NGINX reverse proxy note | The deployment section below |

### Models and relationships

```
User 1â”€â”€1 Profile
User 1â”€â”€* Enrollment *â”€â”€1 Course
Course 1â”€â”€* Lesson
Course 1â”€â”€* Question 1â”€â”€* Choice
Enrollment 1â”€â”€* LessonProgress *â”€â”€1 Lesson
Enrollment 1â”€â”€* QuizAttempt
```

Database rules worth knowing:

- One enrolment per learner per course (`unique_enrollment_per_user_and_course`).
- One progress row per enrolment per lesson (`unique_progress_per_enrollment_and_lesson`).
- One question position per course (`unique_question_position_per_course`).
- Course slugs are unique; `learners` is incremented only when a new enrolment is created.
- Sign-up stores the email as both the username and the email, and creates the profile automatically through a signal.

### Validation rules (server side)

| Field | Rule |
| --- | --- |
| Full name | Required, at least 2 characters |
| Email | Required, valid format, not already registered (case-insensitive) |
| Weekly goal | Whole number from 1 to 40 |
| Password | At least 8 characters, at least one letter and one number, not entirely numeric |
| Password confirmation | Must match the first password |
| Terms | Must be accepted |
| Course title, slug, description | Required; slug must be unique |

Errors are rendered next to the field with `role="alert"` and `aria-invalid` on the input.

### AI question generation (staff)

1. Open a course as staff and press **Generate questions from a file**.
2. Upload a **PDF, DOCX, TXT or MD** course file (up to 10 MB).
3. Ilm extracts the text, splits it into numbered sections, and asks the configured AI provider for at least **10 quiz questions** and at least **30 final exam questions**, spread across the whole file. The final exam is requested in batches, each covering a different part of the document, so one long request cannot stall the whole job.
4. The review page shows every question with its correct answer, plus a **section-by-section coverage report**. Sections that produced no questions are highlighted, and nothing is published while the set is below the minimum.
5. Choose which sets to replace and press **Publish**. Until then, learners see nothing new.

Both providers speak JSON:

| Variable | Meaning |
| --- | --- |
| `AI_PROVIDER` | `gemini` (default) or `nvidia` |
| `GEMINI_API_KEY`, `GEMINI_MODEL` | Google Gemini API key and model |
| `NVIDIA_API_KEY`, `NVIDIA_MODEL` | NVIDIA API key and model (OpenAI-compatible endpoint) |

The provider call lives in `catalog/services/generation.py`; the file parsing lives in `catalog/services/extraction.py`.

## Automated tests

Run the suite from this folder:

```bash
python manage.py test
```

Expected result: **43 tests, all passing**. The suite covers models, relations, search and filters, enrolment, lesson toggling, quiz and final exam scoring, file extraction, AI generation parsing, review and publishing, sign-up validation, login/logout, role permissions, staff CRUD and the custom 404 page (with `DEBUG=False`). The AI calls are mocked in the tests, so the suite needs no API key or network.

### Test cases (the required table of 10)

| # | Test case | Steps | Expected result | Automated test | Result |
| --- | --- | --- | --- | --- | --- |
| 1 | Catalog search | Open `/courses/?q=python` | Only "Python for Absolute Beginners" is listed, count says 1 | `CatalogViewTests.test_search_and_filters_are_server_side` | Pass |
| 2 | Empty search state | Open `/courses/?q=zzzz` | "No courses match those filters" empty state | `CatalogViewTests.test_search_and_filters_are_server_side` | Pass |
| 3 | Category and level filters | Open `/courses/?category=programming` and `?level=beginner` | Only matching courses are returned | `CatalogViewTests.test_search_and_filters_are_server_side` | Pass |
| 4 | Unpublished course | Set `is_published=False` and open the catalog | Course disappears from the list and its detail URL returns 404 | `CatalogViewTests.test_catalog_hides_unpublished_courses` | Pass |
| 5 | Enrol once | Signed-in learner POSTs the enrol URL twice | One enrolment row; `learners` increases by one only | `LearningFlowTests.test_enrolling_creates_one_enrollment` | Pass |
| 6 | Lesson toggle | POST the lesson toggle URL, then POST again | First adds progress, second removes it | `LearningFlowTests.test_toggle_lesson_adds_then_removes_progress` | Pass |
| 7 | Quiz scoring | Submit one correct and one wrong answer | Attempt saved with score 1/2 and 50% | `LearningFlowTests.test_quiz_scores_and_saves_attempt` | Pass |
| 8 | No GET mutations | GET the lesson toggle URL | 405 response, no progress created | `LearningFlowTests.test_get_requests_do_not_change_progress` | Pass |
| 9 | Sign up valid | Submit name, email, goal, matching passwords, terms | User, profile and session created, redirect to dashboard | `SignUpTests.test_sign_up_creates_user_profile_and_logs_in` | Pass |
| 10 | Sign up invalid | Submit bad email, goal 99, short password, mismatch, no terms | One clear message per problem, no user created | `SignUpTests.test_sign_up_validates_each_field` | Pass |
| 11 | Duplicate email | Sign up twice with the same email | "An account with this email already exists", still one user | `SignUpTests.test_sign_up_rejects_duplicate_email` | Pass |
| 12 | Login and logout | POST valid credentials, then POST logout | Redirect to dashboard, then home, session cleared | `AuthAndDashboardTests.test_login_and_logout` | Pass |
| 13 | Learner blocked from staff page | Signed-in learner opens `/manage/courses/new/` | Redirect to dashboard with a staff-only message | `RoleTests.test_learner_cannot_open_staff_pages` | Pass |
| 14 | Anonymous blocked | Signed out, open `/manage/courses/new/` | Redirect to login with `next` | `RoleTests.test_anonymous_is_sent_to_login_for_staff_pages` | Pass |
| 15 | Staff CRUD | Create, edit, then delete a course as staff | Each step redirects and the database matches | `RoleTests.test_staff_can_create_edit_and_delete_a_course` | Pass |
| 16 | Custom 404 | Request a missing URL with `DEBUG=False` | Custom 404 page with "This page took a different course." | `CustomNotFoundTests.test_custom_404_page_renders` | Pass |
| 17 | File extraction | Upload a TXT course file | Text is extracted and split into sections; `.exe` and near-empty files are rejected | `ExtractionTests` | Pass |
| 18 | AI generation | Mocked provider returns 10 quiz + 30 final questions | Both sets are saved in a draft with a coverage report | `GenerationServiceTests.test_generates_quiz_and_final_with_coverage` | Pass |
| 19 | Too few questions | Provider returns fewer than the minimum | `GenerationError`, nothing is published | `GenerationServiceTests.test_too_few_questions_raises` | Pass |
| 20 | Review and publish | Staff publishes a reviewed draft | Questions and choices created, old set replaced, draft marked published | `GenerationViewTests.test_publish_creates_both_kinds_and_replaces_existing` | Pass |
| 21 | Publish guard | Draft with only 5 quiz questions | Publish is blocked and no questions are created | `GenerationViewTests.test_publish_is_blocked_below_the_minimum` | Pass |
| 22 | Final exam scoring | Submit the final exam form | Attempt saved with `kind=final_exam`; only final exam questions are counted | `FinalExamFlowTests.test_final_exam_submission_scores_only_final_questions` | Pass |

## Project structure

```
ilm-platform/
â”œâ”€â”€ manage.py
â”œâ”€â”€ requirements.txt
â”œâ”€â”€ db.sqlite3                 # created by migrate + seed
â”œâ”€â”€ config/                    # settings, root URLs, custom 404 view
â”œâ”€â”€ catalog/                   # courses, lessons, questions, choices + seed command
â”‚   â”œâ”€â”€ services/              # file extraction and AI question generation
â”‚   â””â”€â”€ management/commands/seed.py
â”œâ”€â”€ accounts/                  # profile, enrolment, progress, attempts, auth views
â”œâ”€â”€ templates/
â”‚   â”œâ”€â”€ base.html              # shared header, messages, footer, skip link
â”‚   â”œâ”€â”€ 404.html
â”‚   â”œâ”€â”€ catalog/
â”‚   â”œâ”€â”€ accounts/
â”‚   â””â”€â”€ staff/                 # course form, AI generation upload and review
â”œâ”€â”€ static/
â”‚   â”œâ”€â”€ css/app.css            # the single shared stylesheet
â”‚   â”œâ”€â”€ js/app.js              # mobile menu, auto-submit, error states
â”‚   â””â”€â”€ images/                # original SVG covers and favicon
â””â”€â”€ .venv/                     # local virtual environment (not part of the ZIP)
```

## Deployment note (bonus: NGINX)

For a real deployment, set the environment variables and serve static files through NGINX:

```bash
export DJANGO_DEBUG=0
export DJANGO_SECRET_KEY="a-long-random-value"
export DJANGO_ALLOWED_HOSTS="ilm.example.com"
python manage.py migrate
python manage.py collectstatic --noinput
gunicorn config.wsgi:application --bind 127.0.0.1:8000
```

```nginx
server {
    listen 80;
    server_name ilm.example.com;

    location /static/ {
        alias /srv/ilm/staticfiles/;
        expires 7d;
    }

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

The request path is: browser â†’ DNS â†’ NGINX (:80) â†’ Gunicorn/Django (:8000) â†’ SQLite â†’ HTML response back through NGINX.

## Security notes

- Passwords are hashed by Django; the demo passwords exist only for sample data.
- Every state-changing form is CSRF-protected; logout is POST-only.
- Mutating endpoints are `POST`-only (`require_POST`), and every learning action requires login.
- Staff pages use both `login_required` and a role check (`is_staff` or `Profile.role == "staff"`).
- Queries are parameterised by the ORM, and templates escape user content by default.
- `SECRET_KEY`, `DEBUG` and `ALLOWED_HOSTS` are read from environment variables for deployment.
- AI provider keys are read from environment variables or the git-ignored `.env` file; no key is stored in the code or the database.
- Uploaded files are parsed in memory and are never written to disk; only the extracted text of a generated draft is stored.
- No real personal data is stored. All course content, names and ratings are fictional.

## Relationship to Phase 1

Phase 1 lives in the sibling `ilm/` folder and remains the static hand-in. Phase 2 reuses its visual system, copy and SVG covers, but replaces `localStorage` with the database, client-side filtering with server-side queries, and JavaScript-only validation with Django forms. The Phase 1 README explains the original pages and design decisions.

## Known limitations

- SQLite is used for the course demo; PostgreSQL would be the production choice.
- Email verification and password reset are not included.
- The quiz is scored on the server but does not yet reveal per-answer explanations.
- Course covers are referenced by path in the course record; uploading images through the staff form is not implemented.
- AI generation runs synchronously inside the request; a real deployment would move it to a background worker.
- AI-written questions always need a human review; the coverage report shows which sections produced questions, not whether each question is factually perfect.
- Scanned PDFs without a text layer are rejected with a clear message.

## Credits

Built as a student capstone project for the Web Development course. Fonts by Google Fonts (Fraunces and Inter). Illustrations and icons authored for this project. Course content is fictional and written for demonstration only.
## A+ copy notes (what changed, and what did not)

- **No behaviour change to the running site:** same URLs, same Django apps/models/views, same templates structure, same database schema, same demo accounts, same AI generation flow.
- **Shared stylesheet name for the rubric:** `templates/base.html` now loads `static/css/styles.css` (the rubric asks for one shared `styles.css`). The original `static/css/app.css` is kept identical so nothing that referenced it breaks.
- **Client-side form validation added:** `static/js/app.js` now validates the sign-up form (required fields, email format, weekly-goal range 1-40, password length/letter+number, password match, terms) and the sign-in form (email format, required password, minimum length). Server-side validation in Django remains the real authority.
- **Small DOM interaction added:** a Show/Hide password toggle is injected on password fields, and the catalog search shows a live "press Apply filters" hint. The existing mobile menu and filter autosubmit remain.
- **Role check consistency:** the staff "Manage courses" / edit links in the dashboard and course detail now use the same staff condition as the header (`is_staff` or `profile.role == "staff"`), so a non-superuser staff profile sees consistent controls.
- **Original left untouched:** `C:\Users\elshinawy\Documents\Default Project\ilm-platform` was not modified.

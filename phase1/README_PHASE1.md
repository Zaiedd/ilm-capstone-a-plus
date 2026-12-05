# Phase 1 — Front End (Ilm)

This folder is the Phase 1 deliverable: a static front end for the Ilm free learning platform (SDG 4 — Quality Education). It is plain HTML, CSS, and JavaScript with no backend.

## Problem and solution

Many learners want short, free, structured lessons but get lost in long, untracked content. Ilm gives a small, calm course catalog where a learner can browse courses, open a lesson, take a quick quiz, and see progress saved on their device.

## Pages (5+ linked, nav on every page)

| Page | File | Purpose |
| --- | --- | --- |
| Home | `index.html` | Hero, live search, featured courses, SDG 4 section, call to action |
| Sign up | `signup.html` | Create-account form with JavaScript validation |
| Sign in | `signin.html` | Sign-in form with JavaScript validation |
| Main feature (catalog) | `courses.html` | Course catalog with live search, subject/level filters, sort, result count, empty state |
| Details (course) | `course.html?id=...` | Course overview, lesson checklist + progress bar, quiz with saved best score |
| My learning | `dashboard.html` | Enrolled courses, progress, quiz scores, reset progress |

Every page shares the same sticky navigation and the same `css/styles.css` and `js/app.js`.

## Front-end requirements mapping

- **5+ linked pages + nav on every page:** the six pages above, linked through the header (and in-page links).
- **2 forms with JavaScript checks:** `signup.html` and `signin.html`. Checks: required fields, email format, weekly-goal number range (1-40), password length/letter+number, password match, terms required. Clear inline error messages + form-level status (`js/app.js`).
- **3+ interactive DOM features:** (1) live catalog filtering/sorting with result count and empty state, (2) lesson checklist that updates the progress bar/percent/count, (3) quiz marking with explanations and saved best score. Also: mobile menu, password show/hide, animated counters.
- **One shared stylesheet:** `css/styles.css` linked from every page; uses classes, ids (`#main`, `#course-root`, `#catalog-empty`, etc.), and the box model (`box-sizing: border-box`, padding/borders/radii/spacing).
- **Styled link states:** global `a:link/:visited/:hover/:active` plus component overrides.
- **Responsive/mobile:** breakpoints at 1024/900/640/400px and no horizontal overflow at small widths.
- **Accessibility:** labels on every form field, alt text on images, skip link, visible focus, `aria-live` status/errors.

## How to run

```bash
cd phase1
python -m http.server 5501
```
Open http://localhost:5501/index.html (or just double-click `index.html`).

## Data

No backend. Progress is stored in the browser `localStorage` (`ilm.user`, `ilm.enrolled`, `ilm.progress`). All course content is fictional test data. Phase 2 replaces this with a Django database and real authentication.

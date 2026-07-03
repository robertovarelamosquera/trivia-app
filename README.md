# Trivia App

A full-stack trivia application: a Flask + PostgreSQL API backing a React frontend.
Users can view questions by category, search questions, add new questions, delete
questions, and play a quiz that randomizes questions (optionally scoped to a category).

## Project Structure

```
backend/    Flask + SQLAlchemy API (see backend/flaskr/__init__.py)
frontend/   React app (create-react-app), proxies API calls to the backend on :5000
```

## Getting Started

### Prerequisites

- Python 3.10+ (tested on 3.14)
- Node.js 18+ (tested on 24) and npm
- PostgreSQL 13+ (tested on 17)

### 1. Database setup

Create the `student` role and the `trivia` / `trivia_test` databases (run as a Postgres
superuser):

```bash
psql -U postgres -f backend/setup-trivia.sql
psql -U postgres -f backend/setup-test.sql
```

Populate both databases with the seed data (6 categories, ~19-23 questions):

```bash
psql -U student -d trivia -f backend/trivia.psql
psql -U student -d trivia_test -f backend/trivia.psql
```

### 2. Backend setup

```bash
cd backend
python -m venv .venv
source .venv/Scripts/activate   # Windows; use .venv/bin/activate on macOS/Linux
pip install -r requirements.txt

export FLASK_APP=flaskr
export FLASK_ENV=development
flask run
```

The API runs on `http://127.0.0.1:5000`.

By default the app connects to `postgresql://student:student@localhost:5432/trivia`.
Override with the `DATABASE_URL` environment variable if your setup differs (e.g. a
managed Postgres instance, or a different local user/password).

### 3. Run the backend tests

```bash
cd backend
source .venv/Scripts/activate
python test_flaskr.py    # 15/15 tests, uses the trivia_test database
```

Override the test database with `TEST_DATABASE_URL` if needed (defaults to
`postgresql://student:student@localhost:5432/trivia_test`).

### 4. Frontend setup

```bash
cd frontend
npm install
npm start
```

Opens `http://localhost:3000`. The dev server proxies unmatched requests to the Flask
backend on port 5000 (`frontend/package.json` → `"proxy"`), so the backend must be
running first.

**Node 17+ note:** this project's `react-scripts`/webpack version predates Node's
OpenSSL 3 default and will fail with `error:0308010C:digital envelope routines::unsupported`
on modern Node. If you hit that, run with the legacy provider:

```bash
NODE_OPTIONS=--openssl-legacy-provider npm start
```

(On Windows PowerShell: `$env:NODE_OPTIONS="--openssl-legacy-provider"; npm start`)

---

## API Documentation

Base URL: `http://127.0.0.1:5000` (no authentication).

All error responses share this shape:

```json
{ "success": false, "error": 404, "message": "resource not found" }
```

Handled error codes: `400` (bad request), `404` (not found), `422` (unprocessable),
`500` (internal server error).

### `GET '/categories'`

Fetches a dictionary of categories in which the keys are the ids and the value is the
corresponding string of the category.

- Request Arguments: None
- Returns: an object with a `categories` key mapping `id → category_string`.

```json
{
  "success": true,
  "categories": {
    "1": "Science",
    "2": "Art",
    "3": "Geography",
    "4": "History",
    "5": "Entertainment",
    "6": "Sports"
  }
}
```

### `GET '/questions?page=${integer}'`

Fetches a paginated set of questions (10 per page), the total number of questions, all
categories, and the current category.

- Request Arguments: `page` (integer, optional, default `1`)
- Returns: `questions`, `total_questions`, `categories`, `current_category` (always
  `null` here — there is no single active category on the full list view).
- Errors: `404` if `page` is out of range (no questions on that page).

```json
{
  "success": true,
  "questions": [
    { "id": 1, "question": "This is a question", "answer": "This is an answer", "difficulty": 5, "category": 2 }
  ],
  "total_questions": 19,
  "categories": { "1": "Science", "2": "Art", "3": "Geography", "4": "History", "5": "Entertainment", "6": "Sports" },
  "current_category": null
}
```

### `GET '/categories/${id}/questions'`

Fetches questions for the category specified by `id`.

- Request Arguments: `id` (integer, path)
- Returns: `questions` (paginated, 10/page via `?page=`), `total_questions`,
  `current_category` (the category's type string).
- Errors: `404` if no category exists with that id.

```json
{
  "success": true,
  "questions": [
    { "id": 20, "question": "What is the heaviest organ in the human body?", "answer": "The Liver", "difficulty": 4, "category": 1 }
  ],
  "total_questions": 3,
  "current_category": "Science"
}
```

### `DELETE '/questions/${id}'`

Deletes the question with the given id.

- Request Arguments: `id` (integer, path)
- Returns: `deleted` (the id that was removed).
- Errors: `404` if no question exists with that id; `422` if the delete fails.

```json
{ "success": true, "deleted": 12 }
```

### `POST '/questions'`

Two behaviors on the same endpoint, distinguished by the request body:

**A. Create a question** — body has `question`/`answer`/`category`/`difficulty` and no `searchTerm`.

- Request Body:
  ```json
  { "question": "Heres a new question string", "answer": "Heres a new answer string", "difficulty": 1, "category": "3" }
  ```
- Returns: `created` (the new question's id). HTTP `201`.
- Errors: `400` if `question`, `answer`, `category`, or `difficulty` is missing; `422` if the insert fails.

```json
{ "success": true, "created": 24 }
```

**B. Search questions** — body has `searchTerm`. Returns any question for which the
search term is a case-insensitive substring.

- Request Body:
  ```json
  { "searchTerm": "this is the term the user is looking for" }
  ```
- Returns: `questions` (all matches, unpaginated), `total_questions`, `current_category` (`null`).
- Errors: `400` if the request body isn't valid JSON. An empty result set is **not** an
  error — it returns `200` with `"questions": []`.

```json
{
  "success": true,
  "questions": [
    { "id": 5, "question": "Whose autobiography is entitled 'I Know Why the Caged Bird Sings'?", "answer": "Maya Angelou", "difficulty": 2, "category": 4 }
  ],
  "total_questions": 1,
  "current_category": null
}
```

### `POST '/quizzes'`

Returns one random question for the quiz, excluding any id already in
`previous_questions`, optionally scoped to a category.

- Request Body:
  ```json
  {
    "previous_questions": [1, 4, 20, 15],
    "quiz_category": { "id": "4", "type": "History" }
  }
  ```
  `quiz_category.id` of `0` (or an absent/empty `quiz_category`) means "all categories."
- Returns: `question` — a single question object, or `null` once every question in
  scope has been exhausted (this is a normal terminal state, not an error).
- Errors: `400` if the request body isn't valid JSON.

```json
{
  "success": true,
  "question": { "id": 9, "question": "What boxer's original name is Cassius Clay?", "answer": "Muhammad Ali", "difficulty": 1, "category": 4 }
}
```

---

## A note on response key casing

The response bodies above use **`snake_case`** keys (`total_questions`,
`current_category`) rather than the `camelCase` (`totalQuestions`, `currentCategory`)
shown in some of the project's reference documentation. This was a deliberate,
verified choice: the actual provided frontend source
(`frontend/src/components/QuestionView.js`, `QuizView.js`) reads
`result.total_questions` and `result.current_category` directly — not the camelCase
form. Matching the real frontend code (confirmed by running the dev-server proxy
against the live backend, see below) is what makes "the frontend loads and functions
correctly," which the camelCase form would silently break (pagination would compute
`Math.ceil(undefined / 10)` → `NaN`).

## What broke during development (and the fixes)

The starter's `requirements.txt` and `models.py` were pinned to 2019-era versions/APIs
that don't run on a modern toolchain. Real, verified fixes:

1. **`psycopg2-binary==2.8.2` has no prebuilt wheel for current Python** and needs a C
   compiler that isn't installed. Moved to a modern, unpinned dependency set instead
   (`Flask>=3.0`, `Flask-SQLAlchemy>=3.1`, `Flask-Cors>=4.0`, `SQLAlchemy>=2.0`,
   `psycopg2-binary>=2.9.10`) — see `requirements.txt` for the exact resolved versions.
2. **`models.py` used the `postgres://` URI scheme**, which SQLAlchemy 1.4+ rejects
   (only `postgresql://` is accepted). Fixed in `setup_db`, with a `DATABASE_URL`
   environment variable override for deployment flexibility.
3. **Flask-SQLAlchemy 3.x requires an active app context** for `db.create_all()` —
   the old `db.app = app` implicit-context pattern no longer works. Fixed by wrapping
   it in `with app.app_context():`.
4. **Flask-SQLAlchemy 3.x raises if `db.init_app()` runs twice on the same Flask app** —
   the starter's `test_flaskr.py` called `setup_db()` once directly and then
   initialized `SQLAlchemy()` a second time by hand. Fixed by threading the test
   database path through `create_app(test_config)` (a parameter already present in the
   scaffold, apparently intended for exactly this) so `setup_db()` runs exactly once.
5. **Node 17+'s OpenSSL 3 default breaks this webpack version** (`error:0308010C:
   digital envelope routines::unsupported`) — documented above with the
   `--openssl-legacy-provider` workaround.

## Testing

`backend/test_flaskr.py` has 15 tests covering every endpoint: at least one success
case and one error case each, plus edge cases (search with no results, quiz exhausting
all questions in a category). All persistence is verified against the real
`trivia_test` Postgres database — no mocking.

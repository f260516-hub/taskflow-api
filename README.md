# TaskFlow API

A production-style REST backend for managing projects and tasks, built with **FastAPI**, **SQLAlchemy 2.0** and **JWT authentication**.

## Features

- Register and log in; passwords hashed with salted PBKDF2-SHA256 (260k iterations), tokens signed as JWTs with expiry
- Each user sees only their own data; other users' resources return 404 so ids don't leak
- Projects and tasks with full CRUD, status (`todo` / `in_progress` / `done`), priority and due dates
- Task listing with filters (status, priority, due before), text search, sorting and pagination
- Per-project statistics: counts by status and priority, overdue tasks, completion rate
- Request validation with Pydantic v2, interactive API docs at `/docs`
- 17 tests (pytest), GitHub Actions CI and a Dockerfile

## Run it

```bash
pip install -r requirements.txt
uvicorn app.main:app --reload
# open http://localhost:8000/docs
```

With Docker:

```bash
docker build -t taskflow-api .
docker run -p 8000:8000 -e TASKFLOW_SECRET_KEY=$(openssl rand -hex 32) taskflow-api
```

Configuration (environment variables): `TASKFLOW_DATABASE_URL` (default SQLite file), `TASKFLOW_SECRET_KEY` (**set this in production**), `TASKFLOW_TOKEN_TTL_MINUTES` (default 60).

## Example

```bash
curl -X POST localhost:8000/auth/register -H 'Content-Type: application/json' \
  -d '{"email":"me@example.com","full_name":"Me","password":"a-long-password"}'
TOKEN=$(curl -s -X POST localhost:8000/auth/login -d 'username=me@example.com&password=a-long-password' | python3 -c 'import sys,json;print(json.load(sys.stdin)["access_token"])')
curl -X POST localhost:8000/projects -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' -d '{"name":"Semester 1"}'
curl -X POST localhost:8000/projects/1/tasks -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' \
  -d '{"title":"Finish lab report","priority":"high","due_date":"2027-01-10"}'
curl "localhost:8000/projects/1/tasks?status=todo&sort=due" -H "Authorization: Bearer $TOKEN"
curl localhost:8000/projects/1/stats -H "Authorization: Bearer $TOKEN"
```

## API

| Method | Path | Description |
|---|---|---|
| POST | `/auth/register` | Create an account |
| POST | `/auth/login` | Get a bearer token (OAuth2 password form) |
| GET | `/auth/me` | Current user |
| GET/POST | `/projects` | List / create projects |
| GET/PATCH/DELETE | `/projects/{id}` | Read / update / delete a project |
| GET | `/projects/{id}/stats` | Project statistics |
| GET/POST | `/projects/{id}/tasks` | List (filter, search, sort, paginate) / create tasks |
| GET/PATCH/DELETE | `/projects/{id}/tasks/{task_id}` | Read / update / delete a task |

## Project layout

```
app/
  main.py        app factory and router wiring
  models.py      SQLAlchemy models (User, Project, Task)
  schemas.py     Pydantic request/response models
  security.py    password hashing and JWT
  deps.py        auth and ownership dependencies
  routers/       auth, projects, tasks
tests/           pytest suite (in-memory SQLite)
```

## Tests

```bash
pip install -r requirements-dev.txt
pytest -q
```

## Built with AI

This project was built openly with AI, as part of learning to ship real software with AI tools.

- **Aoun** chose the project, set the requirements and directs the work.
- **Claude** (Anthropic's AI assistant) designed the architecture and wrote the code, the tests and this README.
- Every feature is covered by automated tests that run on every push with GitHub Actions (see `tests/`).

The goal is not to pretend this was typed by hand. It's to show how to use AI to build something solid: give clear requirements, insist on tests, read and question the result, and keep it maintainable.

## License

MIT

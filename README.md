# Travel Planner API

A REST API for managing travel projects and places from the [Art Institute of Chicago](https://www.artic.edu/).

## Tech Stack

- **FastAPI** — web framework
- **SQLite + SQLAlchemy** — persistence
- **httpx** — async HTTP client for the Art Institute API
- **Pydantic v2** — request/response validation

---

## Running Locally

### Option 1 — Docker Compose (recommended)

```bash
docker-compose up --build
```

The API will be available at `http://localhost:8000`.

### Option 2 — Python virtual environment

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
uvicorn app.main:app --reload
```

---

## Interactive Docs

Once the server is running, open:

- **Swagger UI** — `http://localhost:8000/docs`
- **ReDoc** — `http://localhost:8000/redoc`

---

## Environment Variables

| Variable | Default | Description |
|---|---|---|
| `DATABASE_URL` | `sqlite:///./travel_planner.db` | SQLAlchemy database URL |

---

## API Overview

### Projects

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/projects` | Create a project (optionally with places) |
| `GET` | `/projects` | List projects (`limit`, `offset` query params) |
| `GET` | `/projects/{id}` | Get a single project |
| `PUT` | `/projects/{id}` | Update name / description / start_date |
| `DELETE` | `/projects/{id}` | Delete project (fails if any place is visited) |

### Places

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/projects/{id}/places` | Add a place (validated against Art Institute API) |
| `GET` | `/projects/{id}/places` | List places for a project |
| `GET` | `/projects/{id}/places/{place_id}` | Get a single place |
| `PUT` | `/projects/{id}/places/{place_id}` | Update notes / mark as visited |

---

## Example Requests

### Create a project with places

```bash
curl -X POST http://localhost:8000/projects \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Chicago Art Tour",
    "description": "Must-see paintings",
    "start_date": "2025-07-01",
    "place_ids": [27992, 28560]
  }'
```

### Add a place to an existing project

```bash
curl -X POST http://localhost:8000/projects/1/places \
  -H "Content-Type: application/json" \
  -d '{"external_id": 111628}'
```

### Mark a place as visited

```bash
curl -X PUT http://localhost:8000/projects/1/places/1 \
  -H "Content-Type: application/json" \
  -d '{"is_visited": true}'
```

### List projects with pagination

```bash
curl "http://localhost:8000/projects?limit=10&offset=0"
```

---

## Business Rules

- A project can hold **1–10 places**.
- The same artwork (external ID) cannot be added to the same project twice.
- A project is automatically marked **completed** when all its places are visited.
- A project **cannot be deleted** if any of its places are already visited.
- Every place is validated against the Art Institute of Chicago API before being stored. Artwork titles are **cached in memory** to avoid duplicate API requests.

---

## Running Tests

```bash
pip install -r requirements-dev.txt
pytest
```

The suite (`tests/`) stubs the Art Institute API, so it runs fully offline and
covers project/place CRUD, validation rules, the 1–10 places limit, duplicate
prevention, and the completion lifecycle.

---

## Postman Collection

Import [`Travel_Planner.postman_collection.json`](Travel_Planner.postman_collection.json) into Postman for a ready-made set of requests covering all endpoints.

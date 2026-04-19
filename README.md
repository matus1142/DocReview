# DocReview — Document Review System

A multi-user document review web application for teams to manage workspaces, assign reviewers and revisers, track revise points with images and comments, and export reports to Markdown.

---

![Screenshot](./docs/screenshot.png)

## Quick Start (Docker)

### Prerequisites
- Docker >= 24.0
- Docker Compose >= 2.0

### Deploy

```bash
# Clone / copy the project directory
cd project/

# Build and start all services
docker-compose up --build -d

# Application is now available at:
# http://localhost
```

### Stop
```bash
docker-compose down
```

### Persistent Data
SQLite database is stored in `./data/review_app.db` on the host machine. This folder is mounted into the backend container, so your data persists across restarts.

---

## Local Development (without Docker)

### Backend

```bash
cd backend/
pip install -r requirements.txt
mkdir -p data
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### Frontend

Open `frontend/index.html` directly in a browser **OR** serve it with any static server:

```bash
# With Python
cd frontend/
python -m http.server 3000

# Then update the API base URL in index.html if needed:
# const API = 'http://localhost:8000/api';
```

> **Note:** When running locally without Docker, update the `API` constant in `index.html` from `/api` to `http://localhost:8000/api`.

---

## Features

- **Workspaces** — Create, edit, and delete named workspaces. Duplicate names are prevented at all layers.
- **Reviewer & Reviser** — Assign one reviewer and one person in charge (reviser) per workspace.
- **Revise Points** — Add multiple revise points per workspace with title and status tracking.
- **Status Tracking** — Three states: `Waiting for Revise`, `Waiting for Review`, `Done`.
- **Image Attachments** — Upload images via file picker, drag & drop, or clipboard paste (Ctrl+V / ⌘V).
- **Comments** — Reviewer and reviser each have their own comment and image sections.
- **Autosave** — Changes are automatically saved every 5 seconds. Unsaved changes show a warning on close.
- **Multi-user** — Supports 10+ simultaneous users with SQLite WAL mode and FastAPI async workers.
- **Export** — Download a Markdown report of all revise points for any workspace.

---

## Project Structure

```
project/
├── backend/
│   ├── main.py              # FastAPI app & all API routes
│   ├── models.py            # SQLAlchemy ORM models
│   ├── database.py          # DB connection (WAL mode)
│   ├── schemas.py           # Pydantic request/response schemas
│   ├── requirements.txt     # Python dependencies
│   └── Dockerfile
├── frontend/
│   └── index.html           # Standalone single-page app
├── data/                    # SQLite database (auto-created)
├── nginx.conf               # Nginx reverse proxy config
├── docker-compose.yml
└── README.md
```

---

## API Reference

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/workspaces` | List all workspaces |
| POST | `/api/workspaces` | Create workspace |
| GET | `/api/workspaces/{id}` | Get workspace with revise points |
| PUT | `/api/workspaces/{id}` | Update workspace |
| DELETE | `/api/workspaces/{id}` | Delete workspace |
| GET | `/api/workspaces/{id}/revise-points` | List revise points |
| POST | `/api/workspaces/{id}/revise-points` | Add revise point |
| PUT | `/api/revise-points/{id}` | Update revise point |
| DELETE | `/api/revise-points/{id}` | Delete revise point |
| POST | `/api/revise-points/{id}/images` | Upload image (base64) |
| DELETE | `/api/images/{id}` | Delete image |
| GET | `/api/workspaces/{id}/export` | Export as Markdown |

FastAPI auto-generates interactive API docs at `http://localhost:8000/docs`.

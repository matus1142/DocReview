# Document Review Web Application — Project Plan

## Overview

A multi-user document review web application where teams can manage review workspaces, assign reviewers and revisers, track revise points with images and comments, and export reports to Markdown.

---

## Tech Stack

| Layer | Technology |
|---|---|
| Frontend | Single standalone HTML file (HTML + CSS + JS) |
| Backend | Python 3.11 + FastAPI |
| Database | SQLite (via SQLAlchemy ORM) |
| Real-time / Autosave | Polling (every 5 seconds) via REST API |
| Image Storage | Base64 encoded, stored in SQLite |
| Export | Server-side Markdown generation |
| Containerization | Docker + Docker Compose |

---

## Project File Structure

```
project/
├── backend/
│   ├── main.py              # FastAPI app, all routes
│   ├── models.py            # SQLAlchemy ORM models
│   ├── database.py          # DB connection & session
│   ├── schemas.py           # Pydantic schemas
│   ├── requirements.txt     # Python dependencies
│   └── Dockerfile           # Backend container
├── frontend/
│   └── index.html           # Standalone single-page app
├── docker-compose.yml       # Compose config
└── Plan.md                  # This file
```

---

## Database Schema

### Table: `workspaces`
| Column | Type | Notes |
|---|---|---|
| id | INTEGER PK | Auto-increment |
| name | TEXT UNIQUE | Workspace name (unique enforced at DB + API) |
| review_by | TEXT | Reviewer name |
| revise_by | TEXT | Reviser name |
| created_at | DATETIME | Auto timestamp |
| updated_at | DATETIME | Auto timestamp |

### Table: `revise_points`
| Column | Type | Notes |
|---|---|---|
| id | INTEGER PK | Auto-increment |
| workspace_id | INTEGER FK | References workspaces.id |
| title | TEXT | Short label for the revise point |
| status | TEXT | `waiting_revise` / `waiting_review` / `done` |
| reviewer_comment | TEXT | Comment from reviewer |
| reviser_comment | TEXT | Confirm comment from person in charge |
| review_date | DATETIME | When reviewer last commented |
| revise_date | DATETIME | When reviser last commented |
| created_at | DATETIME | Auto timestamp |
| updated_at | DATETIME | Auto timestamp |

### Table: `revise_point_images`
| Column | Type | Notes |
|---|---|---|
| id | INTEGER PK | Auto-increment |
| revise_point_id | INTEGER FK | References revise_points.id |
| uploaded_by | TEXT | `reviewer` or `reviser` |
| image_data | TEXT | Base64 encoded image |
| created_at | DATETIME | Auto timestamp |

---

## API Endpoints

### Workspaces
| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/workspaces` | List all workspaces |
| POST | `/api/workspaces` | Create workspace (duplicate name → 409) |
| GET | `/api/workspaces/{id}` | Get single workspace with revise points |
| PUT | `/api/workspaces/{id}` | Edit workspace name / review_by / revise_by |
| DELETE | `/api/workspaces/{id}` | Delete workspace |

### Revise Points
| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/workspaces/{id}/revise-points` | List all revise points |
| POST | `/api/workspaces/{id}/revise-points` | Add revise point |
| PUT | `/api/revise-points/{id}` | Edit revise point (comment, status, dates) |
| DELETE | `/api/revise-points/{id}` | Delete revise point |

### Images
| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/revise-points/{id}/images` | Upload image (base64) for reviewer or reviser |
| DELETE | `/api/images/{id}` | Delete image |

### Export
| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/workspaces/{id}/export` | Download workspace as Markdown file |

---

## Frontend Pages / Views

### 1. Home — Workspace List
- Grid of all workspaces with name, reviewer, reviser
- "New Workspace" button → modal form
- Click workspace → navigate to workspace detail
- Edit workspace name inline (with duplicate check)

### 2. Workspace Detail
- Header: workspace name, edit button, reviewer name, reviser name
- Status overview badge
- List of all revise points
- "Add Revise Point" button
- Export to Markdown button

### 3. Revise Point Card (expanded inline)
- Title + Status dropdown `[Waiting for Revise | Waiting for Review | Done]`
- **Reviewer section**: comment textarea, image upload (file picker + clipboard paste)
- **Reviser section**: comment textarea, image upload (file picker + clipboard paste)
- Image gallery with delete button per image
- Timestamps (review date, revise date)

---

## Key Features Implementation Notes

### Duplicate Workspace Name Prevention
- Enforced at DB level (UNIQUE constraint)
- Enforced at API level (409 Conflict response with clear message)
- Enforced at frontend level (real-time check before submit)

### Clipboard Paste for Images
- `document.addEventListener('paste', ...)` captures clipboard image data
- Converts to base64 and POSTs to image upload endpoint
- Works in both reviewer and reviser sections contextually (focus-based)

### Autosave
- Frontend polls every 5 seconds to PUSH any unsaved changes (dirty state tracking)
- Visual indicator: "Saved ✓" / "Saving..." / "Unsaved changes"
- Prevents data loss on tab close (also uses `beforeunload` warning if dirty)

### Multi-user Support (10+ simultaneous)
- FastAPI with `uvicorn` handles concurrent async requests
- SQLite with WAL mode enabled for concurrent reads/writes
- Frontend polls for updates every 10 seconds to sync changes from other users
- Optimistic UI with conflict-safe PUT requests

### Export to Markdown
- Server-side generation (FastAPI returns `.md` file as download)
- Includes: workspace name, review_by, revise_by, status, reviewer comment, reviser comment, review date, revise date — for every revise point
- Images referenced as embedded base64 or noted as "image attached"

---

## Docker Setup

### `Dockerfile` (backend)
- Base: `python:3.11-slim`
- Install dependencies from `requirements.txt`
- Copy backend code
- Run: `uvicorn main:app --host 0.0.0.0 --port 8000`

### `docker-compose.yml`
- **backend** service: port `8000`, volume mount for SQLite persistence (`./data:/app/data`)
- **frontend** service: nginx serving `index.html` on port `80`, proxying `/api` to backend
- Single command: `docker-compose up --build`

---

## Design Aesthetic

- **Theme**: Dark, professional, utilitarian — inspired by code review tools (GitHub PR / Figma comments)
- **Colors**: Deep navy/charcoal background, cool-white text, teal/cyan accent
- **Typography**: Monospace for labels/status, clean sans-serif for body
- **Layout**: Desktop-first, sidebar nav + main content area
- **Animations**: Subtle fade/slide on card expand, smooth status badge transitions

---

## Development Phases

| Phase | Deliverable |
|---|---|
| 1 | Backend: models, DB, all API endpoints |
| 2 | Frontend: home page (workspace list + create/edit) |
| 3 | Frontend: workspace detail + revise point CRUD |
| 4 | Frontend: image upload + clipboard paste |
| 5 | Frontend: autosave + multi-user polling |
| 6 | Export to Markdown |
| 7 | Docker + docker-compose setup |
| 8 | End-to-end testing & polish |

---

## Dependencies

### Backend (`requirements.txt`)
```
fastapi>=0.111.0
uvicorn[standard]>=0.29.0
sqlalchemy>=2.0.0
pydantic>=2.0.0
python-multipart>=0.0.9
aiofiles>=23.0.0
```

### Frontend
- Pure HTML + CSS + Vanilla JS (no npm, no build step)
- Google Fonts (loaded via CDN)

---

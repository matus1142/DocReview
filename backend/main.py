import os
from datetime import datetime
from typing import List

from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from database import Base, engine, get_db
import models
import schemas

# Ensure data directory exists
os.makedirs("data", exist_ok=True)

# Create tables
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Document Review App", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Health ─────────────────────────────────────────────────────────────────────

@app.get("/api/health")
def health():
    return {"status": "ok", "timestamp": datetime.utcnow().isoformat()}


# ── Workspaces ─────────────────────────────────────────────────────────────────

@app.get("/api/workspaces", response_model=List[schemas.WorkspaceOut])
def list_workspaces(db: Session = Depends(get_db)):
    return db.query(models.Workspace).order_by(models.Workspace.updated_at.desc()).all()


@app.post("/api/workspaces", response_model=schemas.WorkspaceOut, status_code=status.HTTP_201_CREATED)
def create_workspace(payload: schemas.WorkspaceCreate, db: Session = Depends(get_db)):
    # Check duplicate name
    existing = db.query(models.Workspace).filter(
        models.Workspace.name == payload.name.strip()
    ).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Workspace name '{payload.name}' already exists."
        )
    ws = models.Workspace(
        name=payload.name.strip(),
        review_by=payload.review_by,
        revise_by=payload.revise_by,
    )
    db.add(ws)
    try:
        db.commit()
        db.refresh(ws)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Workspace name '{payload.name}' already exists."
        )
    return ws


@app.get("/api/workspaces/{workspace_id}", response_model=schemas.WorkspaceDetail)
def get_workspace(workspace_id: int, db: Session = Depends(get_db)):
    ws = db.query(models.Workspace).filter(models.Workspace.id == workspace_id).first()
    if not ws:
        raise HTTPException(status_code=404, detail="Workspace not found")
    return ws


@app.put("/api/workspaces/{workspace_id}", response_model=schemas.WorkspaceOut)
def update_workspace(workspace_id: int, payload: schemas.WorkspaceUpdate, db: Session = Depends(get_db)):
    ws = db.query(models.Workspace).filter(models.Workspace.id == workspace_id).first()
    if not ws:
        raise HTTPException(status_code=404, detail="Workspace not found")

    if payload.name is not None:
        name_stripped = payload.name.strip()
        # Check duplicate name (exclude self)
        conflict = db.query(models.Workspace).filter(
            models.Workspace.name == name_stripped,
            models.Workspace.id != workspace_id
        ).first()
        if conflict:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Workspace name '{name_stripped}' already exists."
            )
        ws.name = name_stripped

    if payload.review_by is not None:
        ws.review_by = payload.review_by
    if payload.revise_by is not None:
        ws.revise_by = payload.revise_by

    ws.updated_at = datetime.utcnow()
    try:
        db.commit()
        db.refresh(ws)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Workspace name already exists."
        )
    return ws


@app.delete("/api/workspaces/{workspace_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_workspace(workspace_id: int, db: Session = Depends(get_db)):
    ws = db.query(models.Workspace).filter(models.Workspace.id == workspace_id).first()
    if not ws:
        raise HTTPException(status_code=404, detail="Workspace not found")
    db.delete(ws)
    db.commit()


# ── Revise Points ──────────────────────────────────────────────────────────────

@app.get("/api/workspaces/{workspace_id}/revise-points", response_model=List[schemas.RevisePointOut])
def list_revise_points(workspace_id: int, db: Session = Depends(get_db)):
    ws = db.query(models.Workspace).filter(models.Workspace.id == workspace_id).first()
    if not ws:
        raise HTTPException(status_code=404, detail="Workspace not found")
    return db.query(models.RevisePoint).filter(
        models.RevisePoint.workspace_id == workspace_id
    ).order_by(models.RevisePoint.created_at.asc()).all()


@app.post("/api/workspaces/{workspace_id}/revise-points", response_model=schemas.RevisePointOut, status_code=201)
def create_revise_point(workspace_id: int, payload: schemas.RevisePointCreate, db: Session = Depends(get_db)):
    ws = db.query(models.Workspace).filter(models.Workspace.id == workspace_id).first()
    if not ws:
        raise HTTPException(status_code=404, detail="Workspace not found")
    rp = models.RevisePoint(
        workspace_id=workspace_id,
        title=payload.title,
        status=payload.status or "waiting_revise",
        reviewer_comment=payload.reviewer_comment,
        reviser_comment=payload.reviser_comment,
    )
    db.add(rp)
    db.commit()
    db.refresh(rp)
    # Touch workspace updated_at
    ws.updated_at = datetime.utcnow()
    db.commit()
    return rp


@app.put("/api/revise-points/{rp_id}", response_model=schemas.RevisePointOut)
def update_revise_point(rp_id: int, payload: schemas.RevisePointUpdate, db: Session = Depends(get_db)):
    rp = db.query(models.RevisePoint).filter(models.RevisePoint.id == rp_id).first()
    if not rp:
        raise HTTPException(status_code=404, detail="Revise point not found")

    if payload.title is not None:
        rp.title = payload.title
    if payload.status is not None:
        rp.status = payload.status
    if payload.reviewer_comment is not None:
        rp.reviewer_comment = payload.reviewer_comment
        rp.review_date = datetime.utcnow()
    if payload.reviser_comment is not None:
        rp.reviser_comment = payload.reviser_comment
        rp.revise_date = datetime.utcnow()
    if payload.review_date is not None:
        rp.review_date = payload.review_date
    if payload.revise_date is not None:
        rp.revise_date = payload.revise_date

    rp.updated_at = datetime.utcnow()

    # Touch workspace updated_at
    ws = db.query(models.Workspace).filter(models.Workspace.id == rp.workspace_id).first()
    if ws:
        ws.updated_at = datetime.utcnow()

    db.commit()
    db.refresh(rp)
    return rp


@app.delete("/api/revise-points/{rp_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_revise_point(rp_id: int, db: Session = Depends(get_db)):
    rp = db.query(models.RevisePoint).filter(models.RevisePoint.id == rp_id).first()
    if not rp:
        raise HTTPException(status_code=404, detail="Revise point not found")
    db.delete(rp)
    db.commit()


# ── Images ─────────────────────────────────────────────────────────────────────

@app.post("/api/revise-points/{rp_id}/images", response_model=schemas.ImageOut, status_code=201)
def add_image(rp_id: int, payload: schemas.ImageCreate, db: Session = Depends(get_db)):
    rp = db.query(models.RevisePoint).filter(models.RevisePoint.id == rp_id).first()
    if not rp:
        raise HTTPException(status_code=404, detail="Revise point not found")
    img = models.RevisePointImage(
        revise_point_id=rp_id,
        uploaded_by=payload.uploaded_by,
        image_data=payload.image_data,
    )
    db.add(img)
    rp.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(img)
    return img


@app.delete("/api/images/{image_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_image(image_id: int, db: Session = Depends(get_db)):
    img = db.query(models.RevisePointImage).filter(models.RevisePointImage.id == image_id).first()
    if not img:
        raise HTTPException(status_code=404, detail="Image not found")
    db.delete(img)
    db.commit()


# ── Export ─────────────────────────────────────────────────────────────────────

STATUS_LABELS = {
    "waiting_revise": "Waiting for Revise",
    "waiting_review": "Waiting for Review",
    "done": "Done",
}


@app.get("/api/workspaces/{workspace_id}/export")
def export_workspace(workspace_id: int, db: Session = Depends(get_db)):
    ws = db.query(models.Workspace).filter(models.Workspace.id == workspace_id).first()
    if not ws:
        raise HTTPException(status_code=404, detail="Workspace not found")

    lines = []
    lines.append(f"# {ws.name}")
    lines.append("")
    lines.append(f"**Review By:** {ws.review_by or '—'}")
    lines.append(f"**Revise By:** {ws.revise_by or '—'}")
    lines.append(f"**Created:** {ws.created_at.strftime('%Y-%m-%d %H:%M:%S')} UTC")
    lines.append(f"**Last Updated:** {ws.updated_at.strftime('%Y-%m-%d %H:%M:%S')} UTC")
    lines.append("")
    lines.append("---")
    lines.append("")

    rps = db.query(models.RevisePoint).filter(
        models.RevisePoint.workspace_id == workspace_id
    ).order_by(models.RevisePoint.created_at.asc()).all()

    if not rps:
        lines.append("*No revise points recorded.*")
    else:
        for i, rp in enumerate(rps, 1):
            status_label = STATUS_LABELS.get(rp.status, rp.status)
            lines.append(f"## Revise Point {i}: {rp.title}")
            lines.append("")
            lines.append(f"**Status:** {status_label}")
            lines.append(f"**Created:** {rp.created_at.strftime('%Y-%m-%d %H:%M:%S')} UTC")
            lines.append("")

            lines.append("### Reviewer")
            lines.append(f"**Name:** {ws.review_by or '—'}")
            if rp.review_date:
                lines.append(f"**Review Date:** {rp.review_date.strftime('%Y-%m-%d %H:%M:%S')} UTC")
            lines.append("")
            if rp.reviewer_comment:
                lines.append("**Comment:**")
                lines.append("")
                lines.append(rp.reviewer_comment)
                lines.append("")
            else:
                lines.append("**Comment:** *No comment*")
                lines.append("")

            reviewer_images = [img for img in rp.images if img.uploaded_by == "reviewer"]
            if reviewer_images:
                lines.append(f"**Attachments:** {len(reviewer_images)} image(s) attached")
                lines.append("")

            lines.append("### Person in Charge (Reviser)")
            lines.append(f"**Name:** {ws.revise_by or '—'}")
            if rp.revise_date:
                lines.append(f"**Revise Date:** {rp.revise_date.strftime('%Y-%m-%d %H:%M:%S')} UTC")
            lines.append("")
            if rp.reviser_comment:
                lines.append("**Comment:**")
                lines.append("")
                lines.append(rp.reviser_comment)
                lines.append("")
            else:
                lines.append("**Comment:** *No comment*")
                lines.append("")

            reviser_images = [img for img in rp.images if img.uploaded_by == "reviser"]
            if reviser_images:
                lines.append(f"**Attachments:** {len(reviser_images)} image(s) attached")
                lines.append("")

            lines.append("---")
            lines.append("")

    md_content = "\n".join(lines)
    safe_name = ws.name.replace(" ", "_").replace("/", "-")
    filename = f"{safe_name}_review_report.md"

    return Response(
        content=md_content,
        media_type="text/markdown",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )

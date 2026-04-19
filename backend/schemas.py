from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel


# ── Images ────────────────────────────────────────────────────────────────────

class ImageCreate(BaseModel):
    uploaded_by: str  # reviewer | reviser
    image_data: str   # base64 string


class ImageOut(BaseModel):
    id: int
    revise_point_id: int
    uploaded_by: str
    image_data: str
    created_at: datetime

    model_config = {"from_attributes": True}


# ── Revise Points ──────────────────────────────────────────────────────────────

class RevisePointCreate(BaseModel):
    title: str
    status: Optional[str] = "waiting_revise"
    reviewer_comment: Optional[str] = None
    reviser_comment: Optional[str] = None


class RevisePointUpdate(BaseModel):
    title: Optional[str] = None
    status: Optional[str] = None
    reviewer_comment: Optional[str] = None
    reviser_comment: Optional[str] = None
    review_date: Optional[datetime] = None
    revise_date: Optional[datetime] = None


class RevisePointOut(BaseModel):
    id: int
    workspace_id: int
    title: str
    status: str
    reviewer_comment: Optional[str]
    reviser_comment: Optional[str]
    review_date: Optional[datetime]
    revise_date: Optional[datetime]
    created_at: datetime
    updated_at: datetime
    images: List[ImageOut] = []

    model_config = {"from_attributes": True}


# ── Workspaces ─────────────────────────────────────────────────────────────────

class WorkspaceCreate(BaseModel):
    name: str
    review_by: Optional[str] = None
    revise_by: Optional[str] = None


class WorkspaceUpdate(BaseModel):
    name: Optional[str] = None
    review_by: Optional[str] = None
    revise_by: Optional[str] = None


class WorkspaceOut(BaseModel):
    id: int
    name: str
    review_by: Optional[str]
    revise_by: Optional[str]
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class WorkspaceDetail(WorkspaceOut):
    revise_points: List[RevisePointOut] = []

    model_config = {"from_attributes": True}

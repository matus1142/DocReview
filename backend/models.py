from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from database import Base


class Workspace(Base):
    __tablename__ = "workspaces"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, nullable=False, index=True)
    review_by = Column(String, nullable=True)
    revise_by = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    revise_points = relationship(
        "RevisePoint", back_populates="workspace", cascade="all, delete-orphan"
    )


class RevisePoint(Base):
    __tablename__ = "revise_points"

    id = Column(Integer, primary_key=True, index=True)
    workspace_id = Column(Integer, ForeignKey("workspaces.id"), nullable=False)
    title = Column(String, nullable=False)
    status = Column(String, default="waiting_revise")  # waiting_revise | waiting_review | done
    reviewer_comment = Column(Text, nullable=True)
    reviser_comment = Column(Text, nullable=True)
    review_date = Column(DateTime, nullable=True)
    revise_date = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    workspace = relationship("Workspace", back_populates="revise_points")
    images = relationship(
        "RevisePointImage", back_populates="revise_point", cascade="all, delete-orphan"
    )


class RevisePointImage(Base):
    __tablename__ = "revise_point_images"

    id = Column(Integer, primary_key=True, index=True)
    revise_point_id = Column(Integer, ForeignKey("revise_points.id"), nullable=False)
    uploaded_by = Column(String, nullable=False)  # reviewer | reviser
    image_data = Column(Text, nullable=False)  # base64 encoded
    created_at = Column(DateTime, default=datetime.utcnow)

    revise_point = relationship("RevisePoint", back_populates="images")

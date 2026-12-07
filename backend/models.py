from datetime import datetime, timezone  # For UTC timestamps
from typing import List, Optional  # Type hints for optional and list fields
from uuid import uuid4  # Generates random unique IDs (UUIDs)

from sqlmodel import Field, Relationship, SQLModel  # SQLModel tools for tables, columns, and relations


def _uuid() -> str:
    """Helper function that returns a new unique UUID string."""
    return str(uuid4())


def _now() -> datetime:
    """Helper function that returns the current date and time in UTC."""
    return datetime.now(timezone.utc)


# Fixed `def` -> `class` so SQLModel treats Thumbnail as a database table model
class Thumbnail(SQLModel, table=True):
    """Represents a single generated thumbnail belonging to a Job."""

    # Primary key stored as a UUID string (e.g., "550e8400-e29b-41d4-a716-446655440000")
    id: str = Field(default_factory=_uuid, primary_key=True)

    # Foreign key linking this thumbnail to the `id` column of the `job` table
    job_id: str = Field(foreign_key="job.id")

    # Style preset applied to this thumbnail (e.g., "bold", "minimal")
    style_name: str = Field(default="")

    # Hosted URL after uploading to ImageKit; `None` until uploaded
    imagekit_url: Optional[str] = Field(default=None)

    # Tracks progress of this thumbnail ("pending", "uploaded", "failed", etc.)
    status: str = Field(default="pending")

    # Stores an error message if generation or upload fails
    error_message: Optional[str] = Field(default=None)

    # Timestamp set automatically when the record is created
    created_at: datetime = Field(default_factory=_now)

    # Many-to-one relationship: lets you access `thumbnail.job` to get the parent Job object.
    # `back_populates="thumbnails"` links this side to `Job.thumbnails`.
    job: Optional["Job"] = Relationship(back_populates="thumbnails")


class Job(SQLModel, table=True):
    """Represents a user's thumbnail generation request (which can produce 1 to 3 thumbnails)."""

    # Primary key UUID string for the job
    id: str = Field(default_factory=_uuid, primary_key=True)

    # User prompt describing what the thumbnail should look like
    prompt: str = Field(default="")

    # Number of thumbnails requested; `ge=1, le=3` enforces values between 1 and 3
    num_thumbnails: int = Field(default=1, ge=1, le=3)

    # URL of the user's uploaded headshot image
    headshot_url: str = Field(default="")

    # Overall job status (e.g., "pending", "processing", "completed", "failed")
    status: str = Field(default="pending")

    # Timestamp set automatically when the job is created
    created_at: datetime = Field(default_factory=_now)

    # One-to-many relationship: lets you access `job.thumbnails` to get all child Thumbnail rows.
    # Quoted `"Thumbnail"` tells Python/SQLModel to resolve `Thumbnail` even if defined below/after.
    thumbnails: List["Thumbnail"] = Relationship(back_populates="job")

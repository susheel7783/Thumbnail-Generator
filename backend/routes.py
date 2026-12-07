import os
import logging
# Standard library imports
import asyncio  # Used to run background tasks asynchronously and pause between stream checks
import json     # Used to convert Python dictionaries into JSON strings for streaming
import logging  # Used to log messages, warnings, and errors

# Third-party FastAPI & database imports
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from sqlmodel import Session, select

# Local project imports
from database import engine, get_session          # Database connection and session dependency
from models import Job, Thumbnail                 # Database table models
from services.generator import STYLE_ORDER, process_job  # Thumbnail styles and background worker
from services.imagekit_service import get_variants, upload_file  # Image upload and variant helper functions

# Create a logger for this file
logger = logging.getLogger(__name__)

# Create an APIRouter to group all endpoints in this file together
router = APIRouter()


# ==========================================
# 1. REQUEST & RESPONSE SCHEMAS (Pydantic)
# ==========================================
# These classes define what data the API expects to receive and what it sends back.

class CreateJobRequest(BaseModel):
    prompt: str            # Text description of the thumbnail to generate
    num_thumbnails: int    # How many thumbnails to generate (1 to 3)
    headshot_url: str      # URL of the uploaded headshot image


class CreateJobResponse(BaseModel):
    job_id: int            # The ID of the newly created job


class ThumbnailResponse(BaseModel):
    id: int                              # Unique ID of this thumbnail in the database
    style_name: str                      # Visual style name (e.g., "bold", "minimal")
    status: str                          # Current state: e.g., "pending", "uploaded", or "failed"
    imagekit_url: str | None = None      # Final image URL once uploaded (None if not ready yet)
    error_message: str | None = None     # Error details if generation failed
    variants: dict | None = None         # Different sizes/formats of the image


class JobResponse(BaseModel):
    id: int                              # Unique ID of the job
    prompt: str                          # The prompt used for this job
    num_thumbnails: int                  # Number of requested thumbnails
    headshot_url: str                    # Source headshot URL
    status: str                          # Overall job status
    thumbnails: list[ThumbnailResponse]  # List of all thumbnails belonging to this job


# ==========================================
# 2. API ENDPOINTS (ROUTES)
# ==========================================

@router.post("/upload-headshot")
async def upload_headshot(file: UploadFile = File(...)):
    """
    Receives an uploaded image file from the user, uploads it to ImageKit,
    and returns the hosted URL.
    """
    # Read the raw bytes of the uploaded file into memory
    contents = await file.read()

    # Upload those bytes to ImageKit and get back a public URL
    url = upload_file(
        file_bytes=contents,
        file_name=file.filename or "headshot.jpg",
        folder="/headshots",
        content_type=file.content_type or "image/png",
    )
    return {"url": url}


@router.post("/jobs", response_model=CreateJobResponse)
async def create_job(payload: CreateJobRequest, session: Session = Depends(get_session)):
    """
    Creates a new thumbnail generation job in the database and starts
    processing it in the background so the user doesn't have to wait.
    """
    # Validate that the requested number of thumbnails is between 1 and 3
    if payload.num_thumbnails < 1 or payload.num_thumbnails > 3:
        raise HTTPException(status_code=400, detail="num_thumbnails must be between 1 and 3.")

    # Create a new Job row in memory
    job = Job(
        prompt=payload.prompt,
        num_thumbnails=payload.num_thumbnails,
        headshot_url=payload.headshot_url,
    )
    session.add(job)       # Stage the job to be saved
    session.commit()       # Save to the database so the database assigns it an ID
    session.refresh(job)   # Reload the job object so `job.id` is populated

    # Pick the first N styles based on how many thumbnails the user requested
    styles = STYLE_ORDER[: payload.num_thumbnails]

    # Create a Thumbnail row for each selected style and link it to `job.id`
    for style in styles:
        thumb = Thumbnail(
            job_id=job.id,
            style_name=style,
        )
        session.add(thumb)  # Stage each thumbnail to be saved

    # Save all new Thumbnail rows to the database at once
    session.commit()

    # Start `process_job` in the background without blocking this HTTP response
    asyncio.create_task(process_job(job.id))

    # Immediately return the job ID so the frontend can track progress
    return CreateJobResponse(job_id=job.id)


@router.get("/jobs/{job_id}", response_model=JobResponse)
def get_job(job_id: int, session: Session = Depends(get_session)):
    """
    Fetches the current status and details of a specific job and all its thumbnails.
    """
    # Look up the job by its primary key ID
    job = session.get(Job, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found.")

    # Query all thumbnails that belong to this job
    thumbnails = session.exec(select(Thumbnail).where(Thumbnail.job_id == job_id)).all()

    # Convert each database Thumbnail model into a ThumbnailResponse schema
    thumb_response = [
        ThumbnailResponse(
            id=t.id,
            style_name=t.style_name,
            status=t.status,
            imagekit_url=t.imagekit_url,
            error_message=t.error_message,
            # Generate image variants only if the image has been uploaded
            variants=get_variants(t.imagekit_url) if t.imagekit_url else None,
        )
        for t in thumbnails
    ]

    # Return the complete job data along with its list of thumbnails
    return JobResponse(
        id=job.id,
        prompt=job.prompt,
        num_thumbnails=job.num_thumbnails,
        headshot_url=job.headshot_url,
        status=job.status,
        thumbnails=thumb_response,
    )


@router.get("/jobs/{job_id}/stream")
async def stream_job(job_id: int):
    """
    Streams real-time progress updates to the client using Server-Sent Events (SSE).
    Checks the database every 1.5 seconds until every thumbnail finishes or fails.
    """
    async def event_generator():
        # Keep track of thumbnail IDs we already notified the client about
        sent_thumbnails: set[int] = set()

        while True:
            # Open a fresh short-lived database session on each loop iteration
            # so we always read the latest data committed by the background worker
            with Session(engine) as session:
                job = session.get(Job, job_id)

                # If the job doesn't exist, send an error event and close the stream
                if not job:
                    err_payload = json.dumps({"error": "job not found"})
                    yield f"event:error\ndata:{err_payload}\n\n"
                    return

                # Fetch all thumbnails for this job
                thumbnails = session.exec(select(Thumbnail).where(Thumbnail.job_id == job_id)).all()

                for t in thumbnails:
                    # Skip thumbnails we already sent an event for
                    if t.id in sent_thumbnails:
                        continue

                    # If a thumbnail finished uploading, send a `thumbnail_ready` event
                    if t.status == "uploaded":
                        variants = get_variants(t.imagekit_url) if t.imagekit_url else None
                        data = json.dumps(
                            {
                                "thumbnail_id": t.id,
                                "style_name": t.style_name,
                                "imagekit_url": t.imagekit_url,
                                "variants": variants,
                            }
                        )
                        # SSE format requires `event:<name>\ndata:<json>\n\n`
                        yield f"event:thumbnail_ready\ndata:{data}\n\n"
                        sent_thumbnails.add(t.id)

                    # If a thumbnail failed, send a `thumbnail_failed` event
                    elif t.status == "failed":
                        data = json.dumps(
                            {
                                "thumbnail_id": t.id,
                                "style_name": t.style_name,
                                "error": t.error_message,
                            }
                        )
                        yield f"event:thumbnail_failed\ndata:{data}\n\n"
                        sent_thumbnails.add(t.id)

                # Check if every thumbnail has reached a final state ("uploaded" or "failed")
                all_done = all(t.status in ("uploaded", "failed") for t in thumbnails)

                # Once all thumbnails are done and all events have been sent, finish the stream
                if thumbnails and all_done and len(sent_thumbnails) == len(thumbnails):
                    data = json.dumps({"job_id": job_id, "status": job.status})
                    yield f"event:job_completed\ndata:{data}\n\n"
                    return

            # Wait 1.5 seconds before checking the database again
            await asyncio.sleep(1.5)

    # Return a StreamingResponse configured for Server-Sent Events (SSE)
    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",  # Prevent browsers/proxies from caching the stream
            "Connection": "keep-alive",     # Keep the HTTP connection open
            "X-Accel-Buffering": "no",      # Disable buffering in reverse proxies like Nginx
        },
    )

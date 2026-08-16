import asyncio
import logging

from sqlmodel import Session, select
from database import engine
from models import Job, Thumbnail
from services.openai_service import generate_thumbnails
from services.imagekit_service import upload_file

logger=logging.getLogger(__name__)

STYLES={
    "bold dramatic": ("Create a bold and dramatic thumbnail with high contrast, vibrant colors, and dynamic composition."),
    "clean minimal": ("Create a clean and minimal thumbnail with simple design, muted colors, and clear focus on the subject."),
    "vibrant energetic": ("Create a vibrant and energetic thumbnail with bold colors, dynamic elements, and a lively atmosphere.")
}

STYLE_ORDER=["bold dramatic", "clean minimal", "vibrant energetic"]

async def generate_single_thumbnail(thumbnail_id:str,prompt:str,headshot_url:str):
    # DB mark -> Generating
    with Session(engine) as session:
        thumb=session.get(Thumbnail, thumbnail_id)
        thumb.status="generating"
        style_name=thumb.style_name
        session.add(thumb)
        session.commit()
    style_prompt=STYLES[style_name]  
    #AI Call    
    try:
        image_byte = await generate_thumbnails(prompt, style_prompt, headshot_url)
        with Session(engine) as session:
            thumb=session.get(Thumbnail, thumbnail_id)
            job_id=thumb.job_id
         #upload this image   
        url= upload_file(
                file_bytes=image_byte,
                file_name=f"{thumbnail_id}.png",
                folder=f"thumbnails/{job_id}"
            )
        # DB call save the url and mark uploaded
        with Session(engine) as session:
            thumb=session.get(Thumbnail, thumbnail_id)
            thumb.imagekit_url=url
            thumb.status="uploaded"
            session.add(thumb)
            session.commit()
        logger.info(f"Thumbnail {thumbnail_id} generated and uploaded successfully.")
    except Exception as e:
        logger.error(f"Error generating thumbnail {thumbnail_id}: {e}")
        with Session(engine) as session:
            thumb=session.get(Thumbnail, thumbnail_id)
            thumb.status="error"
            thumb.error_message=str(e)[:500]  # Truncate error message to 500 chars
            session.add(thumb)
            session.commit()

async def process_job(job_id:str):
    #mark job as processing
    with Session(engine) as session:
        job=session.get(Job, job_id)
        job.status="processing"
        prompt=job.prompt
        headshot_url=job.headshot_url
        session.add(job)
        session.commit()

        Thumbnails = session.exec(select(Thumbnail).where(Thumbnail.job_id==job_id))
        Thumbnails_ids=[t.id for t in Thumbnails]

        tasks = [
            generate_single_thumbnail(tid, prompt, headshot_url) 
            for tid in Thumbnails_ids
        ]
        # [
        #     generate_single_thumbnail(thumb_1, prompt, headshot_url),
        #     generate_single_thumbnail(thumb_1, prompt, headshot_url),
        #     generate_single_thumbnail(thumb_1, prompt, headshot_url)
        # ]
        await asyncio.gather(*tasks,return_exceptions=True)
    #find all thumbnails for this job
    with Session(engine) as session:
        thumbnails = session.exec(select(Thumbnail).where(Thumbnail.job_id==job_id)).all()
        all_failed = all(t.status == "failed" for t in thumbnails)
        job=session.get(Job, job_id)
        job.status="failed" if all_failed else "completed"
        session.add(job)
        session.commit()
        
        

    
        
import logging
from fastapi import APIRouter, Depends, HTTPException, Request, BackgroundTasks
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from utils.rate_limit import limiter
from typing import List

from database import get_db, async_session_maker
from models.user import User
from models.content import GeneratedContent
from schemas.content import ContentRequest, ContentHistoryResponse
from utils.auth import get_current_user
from services.ai_service import generate_content_stream

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/content", tags=["Content"])


async def _save_generated_text(content_id: int, full_text: str) -> None:
    """Background task to update the DB record with the fully streamed text."""
    try:
        async with async_session_maker() as session:
            result = await session.execute(
                select(GeneratedContent).where(GeneratedContent.id == content_id)
            )
            content = result.scalar_one_or_none()
            if content:
                content.generated_text = full_text
                await session.commit()
                logger.info("Saved generated text for content_id=%d (%d chars)", content_id, len(full_text))
            else:
                logger.warning("Content record %d not found when saving generated text", content_id)
    except Exception as e:
        logger.error("CRITICAL: Database failed to save generated text for content_id=%d. Error: %s", content_id, str(e))
        # Secure audit trail fallback: Write the lost content to a protected local file
        # We deliberately do not log full_text to the main logger to prevent PII leakage to standard monitoring tools.
        try:
            import os
            audit_file = "emergency_content_audit.log"
            with open(audit_file, "a", encoding="utf-8") as f:
                f.write(f"--- FAILED DB COMMIT FOR CONTENT_ID: {content_id} ---\n")
                f.write(f"{full_text}\n\n")
            os.chmod(audit_file, 0o600)  # Restrict permissions so only the app owner can read it
            logger.info("Emergency audit log successfully written for content_id=%d.", content_id)
        except Exception as audit_err:
            logger.error("CRITICAL: Failed to write emergency audit log. Content lost! %s", str(audit_err))


async def _stream_and_accumulate(content_id: int, prompt: str, content_type: str, tone: str, word_count: int):
    """
    Async generator that:
    1. Yields each chunk to the client in real-time (streaming)
    2. Accumulates all chunks internally
    3. Saves the full text to the DB once the stream is done
    """
    full_text = ""
    try:
        async for chunk in generate_content_stream(prompt, content_type, tone, word_count):
            full_text += chunk
            yield chunk
    finally:
        # Save the accumulated text to DB after streaming (success or interruption)
        if full_text:
            await _save_generated_text(content_id, full_text)


@router.post("/generate")
@limiter.limit("10/minute")
async def generate_content(
    request: Request,
    content_request: ContentRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Generate AI content and stream it back in real-time.
    The full text is saved to the database after the stream completes.
    """

    # Quota check
    if current_user.words_remaining < content_request.word_count:
        raise HTTPException(
            status_code=402, 
            detail=f"Payment Required: You only have {current_user.words_remaining} words remaining, but requested {content_request.word_count}."
        )

    # Deduct quota upfront to prevent race conditions
    current_user.words_remaining -= content_request.word_count
    
    # Create a placeholder DB record (will be updated after streaming)
    new_content = GeneratedContent(
        user_id=current_user.id,
        content_type=content_request.content_type,
        prompt=content_request.prompt,
        tone=content_request.tone,
        word_count=content_request.word_count,
        generated_text=""  # Will be filled after streaming
    )
    db.add(new_content)
    await db.commit()
    await db.refresh(new_content)

    # Return streaming response — the generator handles DB update after completion
    return StreamingResponse(
        _stream_and_accumulate(
            new_content.id,
            content_request.prompt,
            content_request.content_type,
            content_request.tone,
            content_request.word_count
        ),
        media_type="text/event-stream"
    )


@router.get("/history", response_model=List[ContentHistoryResponse])
async def get_history(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(GeneratedContent)
        .where(GeneratedContent.user_id == current_user.id)
        .order_by(GeneratedContent.created_at.desc())
    )
    contents = result.scalars().all()
    return contents


@router.delete("/history/{content_id}")
async def delete_history(
    content_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(GeneratedContent)
        .where(GeneratedContent.id == content_id)
        .where(GeneratedContent.user_id == current_user.id)
    )
    content = result.scalar_one_or_none()

    if not content:
        raise HTTPException(status_code=404, detail="Content not found")

    await db.delete(content)
    await db.commit()
    return {"message": "Content deleted successfully"}

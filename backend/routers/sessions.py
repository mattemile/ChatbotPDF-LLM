#API per gestione sessione
import logging
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session as DBSession

from ..database import get_db, run_sync
from ..models import Session, ChatMessage
from ..schemas import SessionResponse, MessageResponse, SourceReference

router = APIRouter(prefix="/api/v1", tags=["sessions"])
logger = logging.getLogger("chatbotmvp.sessions")

@router.post("/sessions", response_model=SessionResponse)
async def create_session(db: DBSession = Depends(get_db)):
    """Nuova chat nuova sessione."""
    def _create(db):
        session = Session()
        db.add(session)
        db.commit()
        db.refresh(session)
        return session

    session = await run_sync(_create, db)
    return SessionResponse(
        session_id=session.session_id,
        created_at=session.created_at.isoformat(),
    )


@router.get("/sessions/{session_id}/messages", response_model=list[MessageResponse])
async def get_session_messages(session_id: str, db: DBSession = Depends(get_db)):
    """Return tutti msg della sessione_id."""
    session = await run_sync(
        lambda: db.query(Session).filter(Session.session_id == session_id).first()
    )
    if not session:
        raise HTTPException(status_code=404, detail="Sessione non trovata")
    logger.debug(f"Start get_session_messages")
    messages = await run_sync(
        lambda: db.query(ChatMessage)
        .filter(ChatMessage.session_id == session_id)
        .order_by(ChatMessage.created_at.asc())
        .all()
    )

    result = []
    for msg in messages:
        sources = []
        if msg.sources:
            for s in msg.sources:
                sources.append(SourceReference(
                    pdf_id=s.get("pdf_id", ""),
                    pdf_name=s.get("pdf_name", ""),
                    chunk_text=s.get("chunk_text", ""),
                    page_number=s.get("page_number", 0),
                    similarity_score=s.get("similarity_score", 0.0),
                ))
        else:  logger.debug(f"Source non trovata")

        result.append(MessageResponse(
            message_id=msg.message_id,
            role=msg.role,
            content=msg.content,
            sources=sources,
            cached=msg.cached == "true",
            created_at=msg.created_at.isoformat() if msg.created_at else "",
        ))

    return result

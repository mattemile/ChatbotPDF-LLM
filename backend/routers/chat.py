#API per gestione chat
import time
import uuid
import logging

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session as DBSession

from ..database import get_db, run_sync
from ..models import Session, ChatMessage, UploadedPDF
from ..schemas import ChatRequest, ChatResponse, SourceReference, ChatMetadata
from ..services.cache_service import cache_service as _cache
from ..services.fact_check_service import FactCheckService
from ..services.response_generator import MockResponseGenerator

logger = logging.getLogger("chatbotmvp.chat")
router = APIRouter(prefix="/api/v1", tags=["chat"])
_fact_checker = FactCheckService()
_generator = MockResponseGenerator()


@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest, db: DBSession = Depends(get_db)):
    """Chiamata della chat dove viene anche salvata in cache e check risposta."""
    start = time.time()

    #Ensure session exists
    session_id = request.session_id or str(uuid.uuid4())
    session = await run_sync(
        lambda: db.query(Session).filter(Session.session_id == session_id).first()
    )
    if not session:
        def _create_session(db, sid):
            s = Session(session_id=sid)
            db.add(s)
            db.commit()
        await run_sync(_create_session, db, session_id)
        logger.debug(f"Nuova sessione creata: {session_id}")

    pdf_ids = request.pdf_ids or []

    #Check cache
    cached = await _cache.get(request.question, pdf_ids if pdf_ids else None)
    if cached:
        elapsed_ms = int((time.time() - start) * 1000)
        sources = [SourceReference(**s) for s in cached["sources"]]

        #Save DB
        await _save_messages(db, session_id, request.question, cached["answer"], cached["sources"], cached=True)
        logger.info(f"Cache HIT per sessione {session_id} -  risposta in {elapsed_ms}ms")

        return ChatResponse(
            answer=cached["answer"],
            sources=sources,
            cached=True,
            session_id=session_id,
            metadata=ChatMetadata(model="mock-v1", response_time_ms=elapsed_ms),
        )

    #Return forti PDF
    sources_data: list[dict] = []
    context_chunks: list[str] = []

    if pdf_ids:
        #Crea pdf_id ->mappatgra DB
        pdfs = await run_sync(
            lambda: db.query(UploadedPDF).filter(UploadedPDF.pdf_id.in_(pdf_ids)).all()
        )
        pdf_names = {p.pdf_id: p.name for p in pdfs}

        sources_data = await _fact_checker.retrieve_sources(
            request.question, pdf_ids, pdf_names
        )
        context_chunks = [s["chunk_text"] for s in sources_data]
    else: logger.debug(f"Domanda senza PDF: {request.question[:50]}...")

    #Risposta
    answer = await _generator.generate(request.question, context_chunks or None)

    #Cache la risposta
    await _cache.set(request.question, pdf_ids if pdf_ids else None, answer, sources_data)

    #Save DB
    await _save_messages(db, session_id, request.question, answer, sources_data, cached=False)

    elapsed_ms = int((time.time() - start) * 1000)
    sources = [SourceReference(**s) for s in sources_data]
    logger.info(f"Risposta generata per sessione {session_id} - {len(pdf_ids)} PDF, {len(context_chunks)} chunks, {elapsed_ms}ms")
    return ChatResponse(
        answer=answer,
        sources=sources,
        cached=False,
        session_id=session_id,
        metadata=ChatMetadata(model="mock-v1", response_time_ms=elapsed_ms),
    )

#metodo per salvare sul db
async def _save_messages(
    db: DBSession, #la connessione al database SQLite
    session_id: str, #l'identificativo della conversazione.
    question: str, #domanda
    answer: str, #risposta del mock
    sources: list[dict], #lista fondi pdf
    cached: bool,# True -> redis, false new
) -> None:
    """Mantiene domanda sul db."""
    def _do_save():
        user_msg = ChatMessage(
            session_id=session_id,
            role="user",
            content=question,
        )
        #Mantiene domanda sul db
        history_msg = ChatMessage(
            session_id=session_id,
            role="history",
            content=answer,
            sources=sources,
            cached=str(cached).lower(),
        )
        db.add(user_msg)
        db.add(history_msg)
        db.commit()

    await run_sync(_do_save)

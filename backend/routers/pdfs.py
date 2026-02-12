#API per gestione PDF
import logging
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException
from sqlalchemy.orm import Session as DBSession

from ..database import get_db, run_sync
from ..models import UploadedPDF
from ..schemas import PDFUploadResponse, PDFListItem
from ..services.cache_service import cache_service as _cache
from ..services.pdf_processor import PDFProcessor
from ..config import settings

router = APIRouter(prefix="/api/v1/pdfs", tags=["pdfs"])
logger = logging.getLogger("chatbotmvp.pdfs")
_processor = PDFProcessor()


@router.post("/upload", response_model=PDFUploadResponse)
async def upload_pdf(file: UploadFile = File(...), db: DBSession = Depends(get_db)):
    """Carica un PDF, estrai testo, frammenti e indicizza in ChromaDB."""
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Solo file PDF sono supportati")
    logger.debug(f"Start upload PDF")
    contents = await file.read()
    if len(contents) > settings.MAX_FILE_SIZE:
        raise HTTPException(status_code=400, detail="Il file supera il limite di dimensione")

    #Save
    filepath = _processor.save_file(contents, file.filename)

    #Estrai testo, frammenti e indicizza in ChromaDB.
    try:
        meta = await _processor.process(filepath, file.filename)
    except Exception as e:
        PDFProcessor.delete_file(filepath)
        raise HTTPException(status_code=500, detail=f"Errore nell'elaborazione del PDF: {str(e)}")

    #Save DB
    pdf_record = UploadedPDF(
        pdf_id=meta["pdf_id"],
        session_id="global",
        name=meta["name"],
        filepath=filepath,
        pages=meta["pages"],
        chunks=meta["chunks"],
    )

    def _save_pdf_record(db, pdf_record):
        #Check Session
        from ..models import Session
        global_session = db.query(Session).filter(Session.session_id == "global").first()
        if not global_session:
            db.add(Session(session_id="global"))
            db.commit()
        db.add(pdf_record)
        db.commit()

    await run_sync(_save_pdf_record, db, pdf_record)

    #Nessuna invalidazione cache: pdf nuovo, non puo' essere in nessuna entry di cache
    logger.debug(f"End upload PDF")
    return PDFUploadResponse(
        pdf_id=meta["pdf_id"],
        name=meta["name"],
        pages=meta["pages"],
        chunks=meta["chunks"],
    )


@router.get("", response_model=list[PDFListItem])
async def list_pdfs(db: DBSession = Depends(get_db)):
    """Lista dei pdf."""
    pdfs = await run_sync(
        lambda: db.query(UploadedPDF).order_by(UploadedPDF.uploaded_at.desc()).all()
    )
    return [
        PDFListItem(
            pdf_id=p.pdf_id,
            name=p.name,
            pages=p.pages,
            chunks=p.chunks,
            uploaded_at=p.uploaded_at.isoformat() if p.uploaded_at else "",
        )
        for p in pdfs
    ]


@router.delete("/{pdf_id}")
async def delete_pdf(pdf_id: str, db: DBSession = Depends(get_db)):
    """Cancello PDF."""
    pdf = await run_sync(
        lambda: db.query(UploadedPDF).filter(UploadedPDF.pdf_id == pdf_id).first()
    )
    if not pdf:
        raise HTTPException(status_code=404, detail="PDF non trovato")

    #Cancello collection su ChromaDB
    await _processor.delete(pdf_id)

    #Rimuovo file fisico
    PDFProcessor.delete_file(pdf.filepath)

    #Rimuovo record db
    def _delete_record(db, pdf):
        db.delete(pdf)
        db.commit()

    await run_sync(_delete_record, db, pdf)
    #Invalida solo le entry di cache che usavano questo pdf
    await _cache.invalidate_for_pdf(pdf_id)

    return {"detail": "PDF eliminato con successo"}

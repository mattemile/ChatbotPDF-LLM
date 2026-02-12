from pydantic import BaseModel
from typing import Optional

# Body della richiesta POST /api/v1/chat
class ChatRequest(BaseModel):
    question: str
    pdf_ids: Optional[list[str]] = None
    session_id: Optional[str] = None

#Singola fonte trovata nei PDF (chunk + score)
class SourceReference(BaseModel):
    pdf_id: str
    pdf_name: str
    chunk_text: str
    page_number: int
    similarity_score: float

#Info sulla generazione (modello usato, tempo)
class ChatMetadata(BaseModel):
    model: str
    response_time_ms: int

#Risposta completa di POST /api/v1/chat
class ChatResponse(BaseModel):
    answer: str
    sources: list[SourceReference]
    cached: bool
    session_id: str
    metadata: ChatMetadata

#Risposta dopo upload di un PDF
class PDFUploadResponse(BaseModel):
    pdf_id: str
    name: str
    pages: int
    chunks: int

#Singolo elemento nella lista PDF
class PDFListItem(BaseModel):
    pdf_id: str
    name: str
    pages: int
    chunks: int
    uploaded_at: str

#Statistiche cache Redis
class CacheStatsResponse(BaseModel):
    hits: int
    misses: int
    total_entries: int
    uptime_seconds: int

#Stato di salute dei servizi
class HealthResponse(BaseModel):
    status: str
    redis: bool
    chromadb: bool

#Risposta creazione sessione
class SessionResponse(BaseModel):
    session_id: str
    created_at: str

#Singolo messaggio nella cronologia chat
class MessageResponse(BaseModel):
    message_id: str
    role: str
    content: str
    sources: list[SourceReference]
    cached: bool
    created_at: str

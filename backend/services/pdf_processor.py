import asyncio
import os
import uuid
import logging
import chromadb
from chromadb.config import Settings as ChromaSettings
import pdfplumber

from ..config import settings

# Module-level ChromaDB client (singleton, in-process, telemetry off)
_chroma_client = chromadb.PersistentClient(
    path=settings.CHROMA_PERSIST_DIR,
    settings=ChromaSettings(anonymized_telemetry=False),
)
logger = logging.getLogger("chatbotmvp.pdf_processor")
#variabile di lock
_write_lock = asyncio.Lock()

def get_chroma_client() -> chromadb.PersistentClient:
    return _chroma_client


class PDFProcessor:
    """Gestisce l'estrazione del testo PDF, la suddivisione in blocchi e l'indicizzazione di ChromaDB"""

    CHUNK_SIZE = 1000
    CHUNK_OVERLAP = 200

    def __init__(self) -> None:
        self.client = _chroma_client

    def _extract_text(self, filepath: str) -> list[dict]:
        """Con pdfplumber estra il testo"""
        pages: list[dict] = []
        with pdfplumber.open(filepath) as pdf:
            for i, page in enumerate(pdf.pages):
                text = page.extract_text() or ""
                pages.append({"page_number": i + 1, "text": text})
        return pages

    def _split_into_chunks(self, pages: list[dict]) -> list[dict]:
        """Split il te4sto in blocchi da 1000 caratteri"""
        chunks: list[dict] = []
        chunk_index = 0

        for page in pages:
            text = page["text"]
            if not text.strip():
                logger.warning("fine doc")
                continue

            start = 0
            while start < len(text):
                end = start + self.CHUNK_SIZE
                chunk_text = text[start:end]

                chunks.append({
                    "chunk_index": chunk_index,
                    "page_number": page["page_number"],
                    "text": chunk_text,
                })
                chunk_index += 1
                start += self.CHUNK_SIZE - self.CHUNK_OVERLAP

        return chunks

    async def process(self, filepath: str, pdf_name: str) -> dict:
        """Estrarre il testo dal PDF

       Restituisce metadati: pdf_id, nome, conteggio pagine, conteggio blocchi
        """
        pdf_id = str(uuid.uuid4())

        loop = asyncio.get_event_loop()
        pages = await loop.run_in_executor(None, self._extract_text, filepath)
        chunks = self._split_into_chunks(pages)

        #Indicizza i blocchi in ChromaDB in una raccolta dedicata
        if chunks:
            async with _write_lock:
                collection = self.client.get_or_create_collection(name=f"pdf_{pdf_id}")
                await loop.run_in_executor(
                    None,
                    lambda: collection.add(
                        ids=[f"{pdf_id}_chunk_{c['chunk_index']}" for c in chunks],
                        documents=[c["text"] for c in chunks],
                        metadatas=[
                            {
                                "pdf_id": pdf_id,
                                "pdf_name": pdf_name,
                                "page_number": c["page_number"],
                                "chunk_index": c["chunk_index"],
                            }
                            for c in chunks
                        ],
                    ),
                )

        return {
            "pdf_id": pdf_id,
            "name": pdf_name,
            "pages": len(pages),
            "chunks": len(chunks),
        }

    async def delete(self, pdf_id: str) -> None:
        """Rimuove PDF dalla collection"""
        collection_name = f"pdf_{pdf_id}"
        try:
            async with _write_lock:
                loop = asyncio.get_event_loop()
                await loop.run_in_executor(
                    None,
                    self.client.delete_collection,
                    collection_name,
                )
        except Exception:
                logger.warning("Errore rimozione file da db ")

    def save_file(self, file_bytes: bytes, filename: str) -> str:
        """Save uploaded PDF to disk. Returns the file path."""
        safe_name = f"{uuid.uuid4()}_{filename}"
        filepath = os.path.join(settings.PDF_STORAGE_DIR, safe_name)
        with open(filepath, "wb") as f:
            f.write(file_bytes)
        return filepath

    @staticmethod
    def delete_file(filepath: str) -> None:
        """Rimuove PDF dal disco"""
        try:
            os.remove(filepath)
        except FileNotFoundError:
                 logger.warning("Errore rimozione file da disco ")

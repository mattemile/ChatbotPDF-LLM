import asyncio
import logging
from .pdf_processor import get_chroma_client

logger = logging.getLogger("chatbotmvp.fact_check_service")

class FactCheckService:
    """Recupera frammenti di documenti rilevanti tramite la similarità dei vettori ChromaDB"""

    TOP_K = 3  #Numero di blocchi da recuperare per PDF, scelto 3 per non dare troppi chunk totali

    def __init__(self) -> None:
        self.client = get_chroma_client()

    async def _query_single_pdf(
        self,
        loop: asyncio.AbstractEventLoop,
        pdf_id: str,
        question: str,
        pdf_names: dict[str, str],
    ) -> list[dict]:
        """Query ChromaDB per una singola collection PDF"""
        collection_name = f"pdf_{pdf_id}"
        try:
            collection = self.client.get_collection(name=collection_name)
        except Exception:
            logger.warning("collection errore ")
            return []

        #Query
        results = await loop.run_in_executor(
            None,
            lambda col=collection: col.query(
                query_texts=[question],
                n_results=self.TOP_K,
            ),
        )

        if not results or not results["documents"] or not results["documents"][0]:
            logger.warning("collection errore ")
            return []

        sources = []
        documents = results["documents"][0]
        metadatas = results["metadatas"][0]
        distances = results["distances"][0]

        for doc, meta, distance in zip(documents, metadatas, distances):
            #ChromaDB restituisce la distanza L2; convertila in un punteggio di similarità 0-1
            similarity = max(0.0, 1.0 / (1.0 + distance))
            sources.append({
                "pdf_id": pdf_id,
                "pdf_name": pdf_names.get(pdf_id, meta.get("pdf_name", "Unknown")),
                "chunk_text": doc,
                "page_number": meta.get("page_number", 0),
                "similarity_score": round(similarity, 4),
            })

        return sources

    async def retrieve_sources(
        self,
        question: str,
        pdf_ids: list[str],
        pdf_names: dict[str, str],
    ) -> list[dict]:
        """Esegui una query su ChromaDB per ogni PDF e ottieni blocchi sorgente classificati

        Argomenti:
            domanda: la domanda dell'utente.
            pdf_ids: elenco di ID PDF da cercare.
            pdf_names: mappatura di pdf_id -> pdf_name per la visualizzazione.

        Restituisce:
            elenco di dizionari sorgente ordinati per punteggio di similarità (decrescente).
        """
        loop = asyncio.get_running_loop()

        #Query parallele su tutti i PDF con gather invece di loop sequenziale
        tasks = [
            self._query_single_pdf(loop, pdf_id, question, pdf_names)
            for pdf_id in pdf_ids
        ]
        results = await asyncio.gather(*tasks)

        #Appiattisci risultati
        all_sources = []
        for source_list in results:
            all_sources.extend(source_list)

        #Ordina
        all_sources.sort(key=lambda s: s["similarity_score"], reverse=True)
        return all_sources

import asyncio #serve per simulare operazioni asincrone (come una chiamata a un’API esterna)
import random #per rendere le risposte meno ripetitive
import logging

from abc import ABC, abstractmethod #per definire un’interfaccia astratta

#Questo file definisce un’astrazione per generare risposte tipo chatbot/LLM e una
#implementazione finta (mock) usata per test, demo o sviluppo iniziale.

logger = logging.getLogger("chatbotmvp.response_generator")

class ResponseGenerator(ABC):
    """Interfaccia astratta per generare risposte in chat"""

    @abstractmethod
    async def generate(self, question: str, context: list[str] | None = None) -> str:
        ...


class MockResponseGenerator(ResponseGenerator):
    """Mock per simulare LLM"""

    GENERIC_TEMPLATES = [
        "Questa e una domanda interessante: \"{q}\". In un sistema di produzione, un LLM analizzerebbe il contesto per fornire una risposta dettagliata e accurata.",
        "Riguardo a \"{q}\": al momento sto operando in modalita mock. Un modello reale fornirebbe un'analisi approfondita basata sulla sua conoscenza.",
        "La tua domanda \"{q}\" tocca un argomento rilevante. In fase di produzione, questa risposta verrebbe generata da un modello linguistico avanzato.",
        "Grazie per la domanda: \"{q}\". Questa e una risposta simulata. Il sistema e progettato per integrare facilmente un LLM reale in futuro.",
        "Ho ricevuto la tua domanda: \"{q}\". Attualmente le risposte sono simulate per il test tecnico. L'architettura supporta l'integrazione di qualsiasi LLM compatibile.",
    ]

    CONTEXT_TEMPLATES = [
        "In base ai documenti forniti, {chunk}. Per maggiori dettagli, consulta i documenti allegati.",
        "Dai documenti caricati emerge che: {chunk}. Questa informazione potrebbe essere utile per approfondire la tua domanda.",
        "Analizzando i documenti disponibili, ho trovato che: {chunk}. Ti consiglio di verificare direttamente le fonti per ulteriori dettagli.",
        "Secondo quanto riportato nei documenti: {chunk}. Se hai bisogno di ulteriori chiarimenti, posso cercare altre informazioni nei file caricati.",
    ]

    async def generate(self, question: str, context: list[str] | None = None) -> str:
        """Genera risposta mock"""
        await asyncio.sleep(random.uniform(0.5, 1.5))
        logger.debug(f"contect {context}")
        if context:
            logger.debug(f"contect trovati {len(context)}")
            #Se la domanda è allegata a dei pdf 
            chunk_excerpt = context[0][:200].strip()
            template = random.choice(self.CONTEXT_TEMPLATES)
            return template.format(chunk=chunk_excerpt)

        template = random.choice(self.GENERIC_TEMPLATES)
        return template.format(q=question[:100])

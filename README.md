# Chatbot MVP PDF

Chatbot basato su documenti PDF. Permette di caricare PDF, faer domande, e verifica le risposte con le fonti dei documenti originali.
In questa prima versione la risposta all'utente non è generata da un LLM ma mockata con delle risposte di default.

## Avvio

docker compose up --build

## Docker Compose (3 container) 

## Frontend
Frontend (React)
Chat classica con messaggi
Upload PDF tramite drag & drop o bottone
Sotto ogni risposta: pulsante "Verifica fonti" che espande un pannello con i chunk recuperati, nome del PDF, e score di similarità
Indicatore "(da cache)" quando la risposta viene dalla cache
Nginx serve i file statici React e fa da reverse proxy: tutte le chiamate /api/* vengono inoltrate al backend. 

## Backend
(FastAPI + ChromaDB + SQLite) — porta 8001.
Un singolo servizio Python che espone le API REST, gestisce i PDF, genera le risposte e interroga il database vettoriale. 
ChromaDB gira in-process come libreria Python, non come container separato.
BE suddiviso in 
- Router
- Services
- schemas.py
- models.py

## Redis
porta 6379. 
Cache per le risposte alle domande, dati persistiti su un volume Docker.


### URL dei Servizi
Frontend: http://localhost:3000
Backend API: http://localhost:8001
API Docs: http://localhost:8001/docs
Redis: localhost:6379

## Architettura

Frontend (:3000) -> Backend (:8001) che usa FastAPI + ChromaDB -> Regis (:6379)
                                                               -> SqlLite (file su disco)

## API Endpoints

| Method | Endpoint | Descrizione |
|--------|----------|-------------|
| POST | `/api/v1/chat` | Invia domanda con fact-checking |
| POST | `/api/v1/pdfs/upload` | Upload PDF (multipart) |
| GET | `/api/v1/pdfs` | Lista PDF caricati |
| DELETE | `/api/v1/pdfs/{pdf_id}` | Elimina PDF |
| GET | `/api/v1/cache/stats` | Statistiche cache Redis |
| GET | `/api/v1/health` | Health check (Redis + ChromaDB) |
| POST | `/api/v1/sessions` | Crea nuova sessione |
| GET | `/api/v1/sessions/{id}/messages` | Messaggi di una sessione |


## Scelte Tecniche e Motivazioni

## Uso di Redis
Redis persiste i dati tra i restart dei container, supporta TTL nativamente. Questo evita problemi di concorrenza nella cache.

## Uso di ChromaDB
ChromaDB gira come libreria Python dentro il backend.
Non usare ChromaDB era la mia prima idea che consisteva in un semplicemente caricamento in memoria i pdf e ogni volta estrarre in contenuto e ricercare una parola o un gruppo di parole. Questo avrebbe portato ad ogni domanda un estrazione, 
in piu la ricerca per parola chiave funziona solo se il PDF contiene esattamente le parole che l'utente ha scritto.
ChromaDB restituisce la distanza L2 cioè quanto è pertinente il pezzo di testo trovato rispetto alla domanda.

## Ollama e LLM in locale
Ho provato una versione dell MVP con l'integrazione di ollama in un quarto container ma, tolto l'eccessivo tempo di eseguizione, mi sembrava troppo, forse per la FASE 2.

## LLM Online
Ho provato una versione dove richiamata un LLM reale ma anche questa strada mi sembrava troppo eccessiva in questa la FASE 1.

## Interfaccia MockResponseGenerator
L'interfaccia ResponseGenerator presente nella classe MockResponseGenerator ha un unico metodo generate(question, context). 
Il mock simula un LLM con delay realistico. Per passare a un LLM reale (OpenAI, Ollama, ecc.) basta creare una nuova implementazione senza toccare il resto del codice.

## Uso di pdfplumber
Mi è sembrato molto utile per estrarre il cotenuto dei PDF

### Gestione concorrenza
- Le richieste HTTP vengono gestite in parallelo grazie all'async
- Per la scrittura su ChromaDB, dato che è libreria sincrona ho usato una variabile di lock,il primo che arriva prende il lucchetto, scrive su ChromaDB, e quando ha finito lo rilascia. Il secondo che arrivava nel frattempo stava in coda ad aspettare il suo turno. Cosi le scritture avvengono una alla volta, in sicurezza.
- Le letture da ChromaDB sono libere e parallele
- Le operazioni di estrazione del PDF, dato che sono le operazione più pesanti vengono spostata in un thread pool separato con run_in_executor. Il thread principale resta libero di gestire altre richieste, mentre un thread secondario fa il lavoro pesante.
- Redis e asincrono e gestisce la concorrenza da solo

### Cache
Ad ogni richiesta viene salvata in cache, ad ogni domanda successiva si controlla se esiste già una chiave uguale, nel caso viene restituita.
Quando arriva una domanda, la prima cosa che fa il backend e controllare se ha gia risposto a quella domanda con quei PDF selezionati. Se si, restituisce la risposta salvata in Redis
Chiave: SHA-256 di normalize(domanda) + sorted(pdf_ids) + model_version
TTL di 60 min.
Non usato in memoria in modo che i dati persiscono su disco

## Uso di DB
SQLite:  quello che salva i dati strutturati  come sessioni,Messaggi e Metadati dei PD-
ChromaDB : salva i vettorni numerici, db semantico.
Esempio:
- Schema riassuntivo:
    Carica PDF:    Disco → ChromaDB (vettori) → SQLite (metadati) → Redis (svuota)
    Domanda:       Redis (cerca) → SQLite (nomi PDF) → ChromaDB (cerca chunk) → Redis (salva) → SQLite (salva messaggi)
    Ricarica:      SQLite (legge messaggi)
    Cancella PDF:  ChromaDB (cancella) → Disco (cancella) → SQLite (cancella) → Redis (svuota)


## Esempio Flusso di Domanda
- L'utente scrive una domanda e ha selezionato dei PDF nella sidebar
- Il frontend invia POST /api/v1/chat con domanda, lista pdf_ids e session_id
- Il backend calcola la chiave cache e controlla Redis
- Se cache HIT → ritorna subito la risposta salvata
- Se cache MISS → FactCheckService interroga ChromaDB per trovare i chunk rilevanti
- I chunk vengono passati al ResponseGenerator come contesto
- Il mock genera una risposta basata sui template + chunk
- La risposta e le fonti vengono salvate in Redis (cache) e in SQLite (storico messaggi)
- Il frontend mostra la risposta con il badge "(da cache)" se era cached, e il bottone "Verifica fonti" per espandere il pannello con i chunk, le pagine e le percentuali di similarita


## PROMPT USATI
Nel file PROMPT.md trovate tutti i promt che ho chiesto a ClaudeCode.

## MIGLIORIE
- Non avere il BE in un unico container
- Integrare un LLM locale (ollama) oppure una chiamata ad un LLM Online
- Aggiungere un auth
- Migliorare la Cache rendendola piu "semantica"
- Migrare a PostgreSQL  
- Passare a Redis Cluster 
- K8s per orchestare i container
- Rimuovere la limitazione del formato PDF 
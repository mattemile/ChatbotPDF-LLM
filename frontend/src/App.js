import React, { useState, useEffect } from 'react';
import './App.css';
import { createSession, listPDFs } from './services/api';
import DocumentUploader from './components/DocumentUploader';
import ChatInterface from './components/ChatInterface';

function App() {
  const [sessionId, setSessionId] = useState(null);
  const [pdfs, setPdfs] = useState([]);
  const [selectedPdfIds, setSelectedPdfIds] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    initSession();
    loadPDFs();
  }, []);

  const initSession = async () => {
    try {
      const stored = localStorage.getItem('chatbotmvp_session');
      if (stored) {
        setSessionId(stored);
        setLoading(false);
        return;
      }
      const session = await createSession();
      setSessionId(session.session_id);
      localStorage.setItem('chatbotmvp_session', session.session_id);
      setLoading(false);
    } catch (err) {
      setError('Errore nella creazione della sessione. Riprova.');
      setLoading(false);
    }
  };

  const loadPDFs = async () => {
    try {
      const list = await listPDFs();
      setPdfs(list);
    } catch (err) {
      console.error('Error loading PDFs:', err);
    }
  };

  const handlePDFsUpdate = async () => {
    await loadPDFs();
  };

  const handleTogglePdf = (pdfId) => {
    setSelectedPdfIds((prev) =>
      prev.includes(pdfId) ? prev.filter((id) => id !== pdfId) : [...prev, pdfId]
    );
  };

  const handleSelectAll = () => {
    if (selectedPdfIds.length === pdfs.length) {
      setSelectedPdfIds([]);
    } else {
      setSelectedPdfIds(pdfs.map((p) => p.pdf_id));
    }
  };

  if (loading) {
    return (
      <div className="app-loading">
        <div className="spinner"></div>
        <p>Inizializzazione...</p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="app-error">
        <p>{error}</p>
        <button onClick={initSession}>Riprova</button>
      </div>
    );
  }

  return (
    <div className="app">
      <header className="app-header">
        <h1>Chatbot PDF</h1>
        <p>Carica documenti PDF e fai domande con fact-checking</p>
      </header>

      <main className="app-main">
        <aside className="sidebar">
          <DocumentUploader
            pdfs={pdfs}
            selectedPdfIds={selectedPdfIds}
            onPDFsUpdate={handlePDFsUpdate}
            onTogglePdf={handleTogglePdf}
            onSelectAll={handleSelectAll}
          />
        </aside>

        <section className="chat-section">
          <ChatInterface
            sessionId={sessionId}
            selectedPdfIds={selectedPdfIds}
          />
        </section>
      </main>
    </div>
  );
}

export default App;

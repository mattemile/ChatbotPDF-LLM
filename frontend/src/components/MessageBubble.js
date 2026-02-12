import React, { useState } from 'react';
import './MessageBubble.css';

function MessageBubble({ message }) {
  const [showSources, setShowSources] = useState(false);

  const isBot = message.type === 'bot';
  const hasSources = message.sources && message.sources.length > 0;

  const formatScore = (score) => {
    return Math.round(score * 100);
  };

  return (
    <div className={`message-bubble ${message.type} ${message.isError ? 'error' : ''}`}>
      <div className="message-content">
        <p>{message.content}</p>
      </div>

      {isBot && !message.isError && (
        <div className="message-actions">
          {hasSources ? (
            <button
              className="sources-button"
              onClick={() => setShowSources(!showSources)}
            >
              {showSources ? 'Nascondi fonti' : `Verifica fonti (${message.sources.length})`}
            </button>
          ) : (
            <span className="no-sources-hint">Nessun documento allegato per la verifica</span>
          )}

          {message.cached && (
            <span className="cache-badge" title="Risposta dalla cache">
              (da cache)
            </span>
          )}

          {message.metadata && (
            <span className="time-badge" title="Tempo di risposta">
              {message.metadata.response_time_ms}ms
            </span>
          )}
        </div>
      )}

      {showSources && hasSources && (
        <div className="sources-panel">
          <h4>Documenti correlati:</h4>
          {message.sources.map((source, index) => (
            <div key={index} className="source-item">
              <div className="source-header">
                <span className="source-icon">PDF</span>
                <span className="source-filename">{source.pdf_name}</span>
                <span className="source-page">pag. {source.page_number}</span>
                <div className="similarity-bar-container">
                  <div
                    className="similarity-bar"
                    style={{ width: `${formatScore(source.similarity_score)}%` }}
                  ></div>
                  <span className="similarity-score">{formatScore(source.similarity_score)}%</span>
                </div>
              </div>
              <blockquote className="source-excerpt">
                {source.chunk_text}
              </blockquote>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

export default MessageBubble;

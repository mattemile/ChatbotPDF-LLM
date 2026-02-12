import React, { useState, useRef, useEffect } from 'react';
import { sendMessage, getSessionMessages } from '../services/api';
import MessageBubble from './MessageBubble';
import './ChatInterface.css';

function ChatInterface({ sessionId, selectedPdfIds }) {
  const [messages, setMessages] = useState([]);
  const [inputValue, setInputValue] = useState('');
  const [loading, setLoading] = useState(false);
  const messagesEndRef = useRef(null);
  const textareaRef = useRef(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  // Load chat history from backend on mount
  useEffect(() => {
    if (!sessionId) return;
    const loadHistory = async () => {
      try {
        const history = await getSessionMessages(sessionId);
        if (history && history.length > 0) {
          const restored = history.map((msg, i) => ({
            id: i,
            type: msg.role === 'user' ? 'user' : 'bot',
            content: msg.content,
            sources: msg.sources || [],
            cached: msg.cached,
          }));
          setMessages(restored);
        }
      } catch (err) {
        console.error('Failed to load history:', err);
      }
    };
    loadHistory();
  }, [sessionId]);

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    const question = inputValue.trim();
    if (!question || loading) return;

    const userMessage = {
      id: Date.now(),
      type: 'user',
      content: question,
    };
    setMessages((prev) => [...prev, userMessage]);
    setInputValue('');
    setLoading(true);

    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
    }

    try {
      const response = await sendMessage(question, selectedPdfIds, sessionId);

      const botMessage = {
        id: Date.now() + 1,
        type: 'bot',
        content: response.answer,
        sources: response.sources || [],
        cached: response.cached,
        metadata: response.metadata,
        sessionId: response.session_id,
      };
      setMessages((prev) => [...prev, botMessage]);
    } catch (err) {
      const errorMessage = {
        id: Date.now() + 1,
        type: 'bot',
        content: 'Si e verificato un errore. Riprova.',
        isError: true,
      };
      setMessages((prev) => [...prev, errorMessage]);
      console.error('Chat error:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSubmit(e);
    }
  };

  const handleTextareaChange = (e) => {
    setInputValue(e.target.value);
    e.target.style.height = 'auto';
    e.target.style.height = Math.min(e.target.scrollHeight, 120) + 'px';
  };

  return (
    <div className="chat-interface">
      <div className="messages-container">
        {messages.length === 0 ? (
          <div className="welcome-message">
            <h3>Benvenuto!</h3>
            <p>Carica dei PDF nella sidebar e selezionali per fare domande con fact-checking.</p>
            <p className="welcome-hint">Puoi anche fare domande senza PDF caricati.</p>
          </div>
        ) : (
          messages.map((message) => (
            <MessageBubble key={message.id} message={message} />
          ))
        )}

        {loading && (
          <div className="loading-indicator">
            <div className="typing-dots">
              <span></span>
              <span></span>
              <span></span>
            </div>
          </div>
        )}

        <div ref={messagesEndRef} />
      </div>

      <form className="input-form" onSubmit={handleSubmit}>
        <textarea
          ref={textareaRef}
          value={inputValue}
          onChange={handleTextareaChange}
          onKeyDown={handleKeyDown}
          placeholder="Scrivi la tua domanda..."
          disabled={loading}
          className="message-input"
          rows={1}
        />
        <button
          type="submit"
          disabled={loading || !inputValue.trim()}
          className="send-button"
        >
          Invia
        </button>
      </form>
    </div>
  );
}

export default ChatInterface;

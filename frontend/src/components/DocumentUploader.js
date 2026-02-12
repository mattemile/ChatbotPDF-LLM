import React, { useState, useRef } from 'react';
import { uploadPDF, deletePDF } from '../services/api';
import './DocumentUploader.css';

function DocumentUploader({ pdfs, selectedPdfIds, onPDFsUpdate, onTogglePdf, onSelectAll }) {
  const [uploading, setUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [error, setError] = useState(null);
  const fileInputRef = useRef(null);

  const handleFileSelect = async (event) => {
    const file = event.target.files[0];
    if (!file) return;

    if (!file.name.toLowerCase().endsWith('.pdf')) {
      setError('Solo file PDF sono supportati');
      return;
    }

    if (file.size > 10 * 1024 * 1024) {
      setError('Il file supera il limite di 10MB');
      return;
    }

    setError(null);
    setUploading(true);
    setUploadProgress(0);

    try {
      await uploadPDF(file, (progress) => {
        setUploadProgress(progress);
      });
      await onPDFsUpdate();
    } catch (err) {
      setError('Errore durante il caricamento. Riprova.');
      console.error('Upload error:', err);
    } finally {
      setUploading(false);
      setUploadProgress(0);
      if (fileInputRef.current) {
        fileInputRef.current.value = '';
      }
    }
  };

  const handleDelete = async (pdfId) => {
    if (!window.confirm('Sei sicuro di voler eliminare questo documento?')) return;

    try {
      await deletePDF(pdfId);
      await onPDFsUpdate();
    } catch (err) {
      setError("Errore durante l'eliminazione");
      console.error('Delete error:', err);
    }
  };

  const allSelected = pdfs.length > 0 && selectedPdfIds.length === pdfs.length;

  return (
    <div className="document-uploader">
      <h2>Documenti PDF</h2>

      <div className="upload-area">
        <input
          type="file"
          accept=".pdf"
          onChange={handleFileSelect}
          disabled={uploading}
          ref={fileInputRef}
          id="file-input"
          className="file-input"
        />
        <label htmlFor="file-input" className={`upload-button ${uploading ? 'disabled' : ''}`}>
          {uploading ? 'Caricamento...' : 'Carica PDF'}
        </label>

        {uploading && (
          <div className="progress-bar">
            <div className="progress-fill" style={{ width: `${uploadProgress}%` }}></div>
          </div>
        )}
      </div>

      {error && <p className="error-message">{error}</p>}

      {pdfs.length > 0 && (
        <>
          <p className="select-hint">Seleziona i documenti da includere nella ricerca</p>
          <div className="select-all-row">
            <label className="checkbox-label">
              <input
                type="checkbox"
                checked={allSelected}
                onChange={onSelectAll}
              />
              <span>Seleziona tutti</span>
            </label>
            <span className="selected-count">{selectedPdfIds.length}/{pdfs.length}</span>
          </div>
        </>
      )}

      <div className="documents-list">
        {pdfs.length === 0 ? (
          <p className="no-documents">Nessun documento caricato</p>
        ) : (
          pdfs.map((pdf) => (
            <div key={pdf.pdf_id} className={`document-item ${selectedPdfIds.includes(pdf.pdf_id) ? 'selected' : ''}`}>
              <label className="checkbox-label doc-checkbox">
                <input
                  type="checkbox"
                  checked={selectedPdfIds.includes(pdf.pdf_id)}
                  onChange={() => onTogglePdf(pdf.pdf_id)}
                />
              </label>
              <span className="document-icon">PDF</span>
              <div className="document-info">
                <span className="document-name" title={pdf.name}>{pdf.name}</span>
                <span className="document-meta">{pdf.pages} pag. | {pdf.chunks} chunk</span>
              </div>
              <button
                className="delete-button"
                onClick={() => handleDelete(pdf.pdf_id)}
                title="Elimina documento"
              >
                X
              </button>
            </div>
          ))
        )}
      </div>
    </div>
  );
}

export default DocumentUploader;

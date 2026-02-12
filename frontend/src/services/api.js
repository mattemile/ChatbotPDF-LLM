import axios from 'axios';

const api = axios.create({
  baseURL: '',
});

// Session API
export const createSession = async () => {
  const response = await api.post('/api/v1/sessions');
  return response.data;
};

// PDF API
export const uploadPDF = async (file, onProgress) => {
  const formData = new FormData();
  formData.append('file', file);

  const response = await api.post('/api/v1/pdfs/upload', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
    onUploadProgress: (progressEvent) => {
      if (onProgress && progressEvent.total) {
        const percent = Math.round((progressEvent.loaded * 100) / progressEvent.total);
        onProgress(percent);
      }
    },
  });
  return response.data;
};

export const listPDFs = async () => {
  const response = await api.get('/api/v1/pdfs');
  return response.data;
};

export const deletePDF = async (pdfId) => {
  const response = await api.delete(`/api/v1/pdfs/${pdfId}`);
  return response.data;
};

// Chat API
export const sendMessage = async (question, pdfIds, sessionId) => {
  const response = await api.post('/api/v1/chat', {
    question,
    pdf_ids: pdfIds && pdfIds.length > 0 ? pdfIds : null,
    session_id: sessionId || null,
  });
  return response.data;
};

// Cache API
export const getCacheStats = async () => {
  const response = await api.get('/api/v1/cache/stats');
  return response.data;
};

// Health API
export const getHealth = async () => {
  const response = await api.get('/api/v1/health');
  return response.data;
};

// Session messages API
export const getSessionMessages = async (sessionId) => {
  const response = await api.get(`/api/v1/sessions/${sessionId}/messages`);
  return response.data;
};

export default api;

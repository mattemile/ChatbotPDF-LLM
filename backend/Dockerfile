#Generato da Claude con promt:"Configura dockerfile per servizio backend"
FROM python:3.11-slim

WORKDIR /app

# Install system dependencies for pdfplumber (uses pdfminer)
RUN apt-get update && \
    apt-get install -y --no-install-recommends gcc && \
    rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY backend/ ./backend/

# Create data directories
RUN mkdir -p /app/data/pdfs /app/data/vectors

EXPOSE 8001

CMD ["uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8001"]

FROM python:3.12-slim

# WeasyPrint core dependencies (Debian Trixie-compatible)
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpangocairo-1.0-0 \
    libpango-1.0-0 \
    libcairo2 \
    libgdk-pixbuf-xlib-2.0-0 \
    libffi-dev \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Indic + Noto font support (separate layer — tolerates missing packages)
RUN apt-get update \
    && apt-get install -y --no-install-recommends fonts-noto fonts-indic 2>/dev/null || true \
    && fc-cache -fv \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]

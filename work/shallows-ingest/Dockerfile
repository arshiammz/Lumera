FROM ubuntu:24.04
ENV DEBIAN_FRONTEND=noninteractive PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
RUN apt-get update && apt-get install -y --no-install-recommends python3 python3-venv tesseract-ocr tesseract-ocr-eng poppler-utils && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements.txt .
RUN python3 -m venv /opt/lumera && /opt/lumera/bin/pip install --no-cache-dir -r requirements.txt
ENV PATH=/opt/lumera/bin:$PATH
COPY . .
RUN useradd --create-home --uid 10001 lumera && PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python -m pytest -q
USER lumera
ENTRYPOINT ["python","ingest.py"]

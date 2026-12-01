# contexto de build: raiz do repositório (para copiar catalog/ e samples/)
FROM python:3.12-slim
WORKDIR /srv
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 CATALOG_DIR=/srv/catalog/ssdf-1.1 SAMPLES_DIR=/srv/samples
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY catalog /srv/catalog
COPY samples /srv/samples
COPY app/backend /srv/backend
WORKDIR /srv/backend
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]

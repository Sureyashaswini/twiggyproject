FROM python:3.12-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .
RUN python scripts/import_dataset.py data/twiggy_genie_v1.zip --reset && \
    python scripts/add_hyderabad_desserts.py && \
    python scripts/add_hyderabad_fastfood.py

ENV MCP_DISABLE_HOST_CHECK=1
ENV PORT=8000
EXPOSE 8000

CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]

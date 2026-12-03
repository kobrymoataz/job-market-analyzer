# Entorno de ejecución Linux con Python 3.12.
FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUTF8=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    LANGSMITH_TRACING=false \
    LANGCHAIN_TRACING_V2=false

WORKDIR /app
RUN apt-get update \
    && apt-get install -y --no-install-recommends git \
    && rm -rf /var/lib/apt/lists/*
COPY requirements.txt ./
RUN python -m pip install --no-cache-dir -r requirements.txt \
    && python -m pip check

# Copiar solo código, configuración y pruebas, nunca las capturas locales.
COPY main.py graph.py app.py panel.py panel_data.py ./
COPY agents/ ./agents/
COPY tests/ ./tests/
COPY scripts/ ./scripts/
COPY .streamlit/ ./.streamlit/
COPY data/README.md ./data/README.md
RUN groupadd --gid 1000 aplicacion \
    && useradd --uid 1000 --gid 1000 --create-home aplicacion \
    && mkdir -p /app/data/raw /app/data/processed /app/reports \
    && chown -R aplicacion:aplicacion /app
USER aplicacion

EXPOSE 8501
HEALTHCHECK --interval=10s --timeout=5s --start-period=20s --retries=5 \
    CMD ["python", "-c", "import urllib.request; r=urllib.request.urlopen('http://127.0.0.1:8501/_stcore/health', timeout=3); r.close()"]
CMD ["python", "-m", "streamlit", "run", "app.py", "--server.address=0.0.0.0", "--server.port=8501", "--server.headless=true"]

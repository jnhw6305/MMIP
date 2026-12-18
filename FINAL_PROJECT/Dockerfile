FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PORT=8765 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 && rm -rf /var/lib/apt/lists/*
COPY requirements-react-lock.txt ./
RUN python -m pip install --no-cache-dir --only-binary=:all: -r requirements-react-lock.txt
COPY autonomous_agent.py react_credit.py train_improved.py evidence_cache_v4.py live_agent.py local_rule_agent.py serve_agent.py ./
COPY uci_credit_full.csv ./
COPY outputs/real_data/ outputs/real_data/
COPY demo/ demo/
RUN useradd --create-home --uid 10001 creditguard
USER creditguard
EXPOSE 8765
HEALTHCHECK --interval=30s --timeout=5s CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8765/api/health',timeout=3)"
CMD ["python","serve_agent.py","--host","0.0.0.0"]

FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /srv

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY access access
COPY app app
COPY contracts contracts
COPY pipeline pipeline
COPY data data
COPY evals evals

# Run as an unprivileged user. logs/ and reports/ are the only places the app writes.
RUN useradd --system --uid 10001 claimsense \
    && mkdir -p logs reports \
    && chown -R claimsense logs reports
USER claimsense

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/healthz', timeout=3)"
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]

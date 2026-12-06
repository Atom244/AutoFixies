FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY autofixes ./autofixes
COPY migrations ./migrations

RUN addgroup --system app \
    && adduser --system --ingroup app app \
    && mkdir -p /app/instance \
    && chown app:app /app/instance

USER app

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "from urllib.request import urlopen; urlopen('http://127.0.0.1:8000/login', timeout=3)" || exit 1

CMD ["sh", "-c", "python -m flask --app autofixes.app db upgrade && python -m flask --app autofixes.app create-admin-from-env && exec gunicorn --bind 0.0.0.0:8000 --workers 2 --access-logfile - --error-logfile - autofixes.app:app"]

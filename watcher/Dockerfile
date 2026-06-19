FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

RUN addgroup --system watcher \
    && adduser --system --ingroup watcher watcher

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY watcher.py .

USER watcher

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD python -c "from pathlib import Path; raise SystemExit(0 if Path('/app/config.yml').is_file() else 1)"

CMD ["python", "-u", "watcher.py"]

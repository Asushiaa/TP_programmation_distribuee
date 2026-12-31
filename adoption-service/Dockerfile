FROM python:3.12-slim

WORKDIR /app

ENV PYTHONPATH=/app
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt \
    && groupadd --system app \
    && useradd --system --gid app --create-home app

COPY --chown=app:app entity ./entity
COPY --chown=app:app repository ./repository
COPY --chown=app:app clients ./clients
COPY --chown=app:app service ./service
COPY --chown=app:app events ./events
COPY --chown=app:app web ./web

USER app

EXPOSE 5001

CMD ["python", "web/app.py"]
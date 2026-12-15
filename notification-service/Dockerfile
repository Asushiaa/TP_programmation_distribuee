FROM python:3.12-slim

WORKDIR /app

ENV PYTHONPATH=/app

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

COPY entity ./entity
COPY repository ./repository
COPY service ./service
COPY events ./events
COPY web ./web

EXPOSE 5002

CMD ["python", "web/app.py"]
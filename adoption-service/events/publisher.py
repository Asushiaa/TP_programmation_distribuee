# Publication des événements d'adoption dans un Redis Stream.

import json
import os
import uuid
from datetime import datetime, timezone

import redis


STREAM_NAME = "refuge.events"

_client = None


def _get_client():
    global _client

    if _client is None:
        _client = redis.Redis(
            host=os.environ.get("REDIS_HOST", "localhost"),
            port=int(os.environ.get("REDIS_PORT", 6379)),
            decode_responses=True,
            socket_connect_timeout=2,
            socket_timeout=2,
        )

    return _client


def publish_event(event_type, adoption_request):
    data = {
        "adoption_id": adoption_request.id,
        "cat_id": adoption_request.cat_id,
        "cat_name": adoption_request.cat_name,
        "applicant_name": adoption_request.applicant_name,
        "applicant_email": adoption_request.applicant_email,
    }

    if event_type in ("adoption.approved", "adoption.rejected"):
        data["decided_at"] = adoption_request.decided_at

    event = {
        "event_id": str(uuid.uuid4()),
        "event_type": event_type,
        "version": 1,
        "occurred_at": datetime.now(timezone.utc).strftime(
            "%Y-%m-%dT%H:%M:%SZ"
        ),
        "producer": "adoption-service",
        "data": data,
    }

    try:
        _get_client().xadd(
            STREAM_NAME,
            {
                "event_type": event_type,
                "payload": json.dumps(event),
            },
        )

    except redis.RedisError as error:
        # Redis en panne : l'API répond quand même.
        # L'erreur est uniquement affichée dans les logs.
        print(
            f"[events] Redis indisponible, événement non publié : {error}",
            flush=True,
        )
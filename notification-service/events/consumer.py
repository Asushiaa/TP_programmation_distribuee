# Lecture des événements du Redis Stream, dans un thread en arrière-plan.
import json
import os
import threading
import time

import redis

STREAM_NAME = "refuge.events"
GROUP_NAME = "notification-service"
CONSUMER_NAME = os.environ.get("HOSTNAME", "worker-1")


def _create_client():
    return redis.Redis(
        host=os.environ.get("REDIS_HOST", "localhost"),
        port=int(os.environ.get("REDIS_PORT", 6379)),
        decode_responses=True,
        socket_connect_timeout=2,
    )


def _create_group(client):
    try:
        client.xgroup_create(STREAM_NAME, GROUP_NAME, id="0", mkstream=True)
    except redis.ResponseError as error:
        if "BUSYGROUP" not in str(error):  # le groupe existe déjà : normal
            raise


def _process(client, notification_service, messages):
    for _stream, entries in messages:
        for message_id, fields in entries:
            try:
                event = json.loads(fields["payload"])
                notification_service.handle_event(event)
            except (KeyError, ValueError) as error:
                print(f"[events] événement illisible {message_id} : {error}", flush=True)
            client.xack(STREAM_NAME, GROUP_NAME, message_id)


def consume_forever(notification_service, client_factory=_create_client):
    client = client_factory()
    pending_checked = False
    while True:
        try:
            _create_group(client)
            if not pending_checked:
                # d'abord les événements reçus mais pas encore confirmés (après un arrêt)
                pending = client.xreadgroup(GROUP_NAME, CONSUMER_NAME, {STREAM_NAME: "0"}, count=100)
                _process(client, notification_service, pending)
                pending_checked = True
            messages = client.xreadgroup(
                GROUP_NAME, CONSUMER_NAME, {STREAM_NAME: ">"}, count=10, block=5000,
            )
            _process(client, notification_service, messages)
        except redis.RedisError as error:
            print(f"[events] Redis indisponible, nouvel essai dans 3 s : {error}", flush=True)
            time.sleep(3)


def start_consumer(notification_service):
    thread = threading.Thread(target=consume_forever, args=(notification_service,), daemon=True)
    thread.start()
    return thread
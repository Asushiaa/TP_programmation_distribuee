# Stockage des notifications : en mémoire (par défaut) ou PostgreSQL (si DATABASE_URL est défini).
import os
import threading
import time
from datetime import timezone

import psycopg

from entity.notification import Notification

COLUMNS = "id, event_id, event_type, recipient_email, subject, body, created_at"


class InMemoryNotificationRepository:
    def __init__(self):
        self.notifications = []
        self.next_id = 1
        self.lock = threading.Lock()  # le consommateur Redis tourne dans un autre thread

    def add_if_new(self, build_notification, event_id):
        # Idempotence : un même événement ne crée jamais deux notifications
        with self.lock:
            if any(n.event_id == event_id for n in self.notifications):
                return None
            notification = build_notification(self.next_id)
            self.next_id += 1
            self.notifications.append(notification)
            return notification

    def find_all(self):
        with self.lock:
            return list(self.notifications)

    def find_by_id(self, notification_id):
        with self.lock:
            for notification in self.notifications:
                if notification.id == notification_id:
                    return notification
            return None


class PostgresNotificationRepository:
    def __init__(self, database_url):
        self.database_url = database_url
        self._init_database()

    def _connect(self):
        return psycopg.connect(self.database_url, connect_timeout=3)

    def _init_database(self):
        # La base peut démarrer après le service : on réessaie pendant ~30 secondes
        for attempt in range(1, 16):
            try:
                with self._connect() as conn:
                    conn.execute("""
                        CREATE TABLE IF NOT EXISTS notifications (
                            id SERIAL PRIMARY KEY,
                            event_id TEXT NOT NULL UNIQUE,
                            event_type TEXT NOT NULL,
                            recipient_email TEXT NOT NULL,
                            subject TEXT NOT NULL,
                            body TEXT NOT NULL,
                            created_at TIMESTAMPTZ NOT NULL
                        )
                    """)
                print("[db] base de données prête", flush=True)
                return
            except psycopg.OperationalError as error:
                print(f"[db] base indisponible (essai {attempt}/15) : {error}", flush=True)
                time.sleep(2)
        raise RuntimeError("Impossible de se connecter à la base de données")

    def add_if_new(self, build_notification, event_id):
        # Idempotence : event_id est UNIQUE, la base refuse les doublons
        notification = build_notification(None)
        with self._connect() as conn:
            row = conn.execute(
                "INSERT INTO notifications (event_id, event_type, recipient_email, "
                "subject, body, created_at) VALUES (%s, %s, %s, %s, %s, %s) "
                "ON CONFLICT (event_id) DO NOTHING RETURNING id",
                (event_id, notification.event_type, notification.recipient_email,
                 notification.subject, notification.body, notification.created_at),
            ).fetchone()
        if row is None:
            return None  # événement déjà traité
        notification.id = row[0]
        return notification

    def find_all(self):
        with self._connect() as conn:
            rows = conn.execute(
                f"SELECT {COLUMNS} FROM notifications ORDER BY id"
            ).fetchall()
        return [_row_to_notification(row) for row in rows]

    def find_by_id(self, notification_id):
        with self._connect() as conn:
            row = conn.execute(
                f"SELECT {COLUMNS} FROM notifications WHERE id = %s", (notification_id,)
            ).fetchone()
        return _row_to_notification(row) if row else None


def _row_to_notification(row):
    notification = Notification(*row[:6])
    notification.created_at = row[6].astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return notification


def create_repository():
    database_url = os.environ.get("DATABASE_URL")
    if database_url:
        return PostgresNotificationRepository(database_url)
    return InMemoryNotificationRepository()
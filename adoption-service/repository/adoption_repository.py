# Stockage des demandes : en mémoire (par défaut) ou PostgreSQL (si DATABASE_URL est défini).
import os
import time
from datetime import timezone

import psycopg

from entity.adoption_request import AdoptionRequest

COLUMNS = ("id, cat_id, cat_name, applicant_name, applicant_email, "
           "message, status, created_at, decided_at")


class InMemoryAdoptionRepository:
    def __init__(self):
        self.requests = []
        self.next_id = 1

    def add(self, adoption_request):
        adoption_request.id = self.next_id
        self.next_id += 1
        self.requests.append(adoption_request)
        return adoption_request

    def update(self, adoption_request):
        return adoption_request  # l'objet de la liste est déjà modifié

    def find_all(self):
        return list(self.requests)

    def find_by_id(self, request_id):
        for adoption_request in self.requests:
            if adoption_request.id == request_id:
                return adoption_request
        return None


class PostgresAdoptionRepository:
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
                        CREATE TABLE IF NOT EXISTS adoption_requests (
                            id SERIAL PRIMARY KEY,
                            cat_id INTEGER NOT NULL,
                            cat_name TEXT NOT NULL,
                            applicant_name TEXT NOT NULL,
                            applicant_email TEXT NOT NULL,
                            message TEXT NOT NULL DEFAULT '',
                            status TEXT NOT NULL DEFAULT 'pending'
                                CHECK (status IN ('pending', 'approved', 'rejected')),
                            created_at TIMESTAMPTZ NOT NULL,
                            decided_at TIMESTAMPTZ
                        )
                    """)
                print("[db] base de données prête", flush=True)
                return
            except psycopg.OperationalError as error:
                print(f"[db] base indisponible (essai {attempt}/15) : {error}", flush=True)
                time.sleep(2)
        raise RuntimeError("Impossible de se connecter à la base de données")

    def add(self, adoption_request):
        with self._connect() as conn:
            row = conn.execute(
                "INSERT INTO adoption_requests (cat_id, cat_name, applicant_name, "
                "applicant_email, message, status, created_at) "
                "VALUES (%s, %s, %s, %s, %s, %s, %s) RETURNING id",
                (adoption_request.cat_id, adoption_request.cat_name,
                 adoption_request.applicant_name, adoption_request.applicant_email,
                 adoption_request.message, adoption_request.status,
                 adoption_request.created_at),
            ).fetchone()
        adoption_request.id = row[0]  # numéro choisi par PostgreSQL
        return adoption_request

    def update(self, adoption_request):
        with self._connect() as conn:
            conn.execute(
                "UPDATE adoption_requests SET status = %s, decided_at = %s WHERE id = %s",
                (adoption_request.status, adoption_request.decided_at, adoption_request.id),
            )
        return adoption_request

    def find_all(self):
        with self._connect() as conn:
            rows = conn.execute(
                f"SELECT {COLUMNS} FROM adoption_requests ORDER BY id"
            ).fetchall()
        return [_row_to_request(row) for row in rows]

    def find_by_id(self, request_id):
        with self._connect() as conn:
            row = conn.execute(
                f"SELECT {COLUMNS} FROM adoption_requests WHERE id = %s", (request_id,)
            ).fetchone()
        return _row_to_request(row) if row else None


def _to_iso(value):
    if value is None:
        return None
    return value.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _row_to_request(row):
    adoption_request = AdoptionRequest(*row[:6])
    adoption_request.status = row[6]
    adoption_request.created_at = _to_iso(row[7])
    adoption_request.decided_at = _to_iso(row[8])
    return adoption_request


def create_repository():
    database_url = os.environ.get("DATABASE_URL")
    if database_url:
        return PostgresAdoptionRepository(database_url)
    return InMemoryAdoptionRepository()
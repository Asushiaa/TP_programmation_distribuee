# Stockage des chats : en mémoire (par défaut) ou PostgreSQL (si DATABASE_URL est défini).
import os
import time

import psycopg

from entity.cat import Cat

INITIAL_CATS = [
    (1, "Milo", "Européen", 2, "available"),
    (2, "Luna", "Siamois", 4, "adopted"),
    (3, "Minouche", "Européen", 3, "available"),
    (4, "Rika", "Chartreux", 5, "available"),
    (5, "Kevninouche", "Inconnu", 1, "available"),
]


class InMemoryCatRepository:
    def __init__(self):
        self.cats = [Cat(*row) for row in INITIAL_CATS]

    def find_all(self):
        return list(self.cats)

    def find_by_id(self, cat_id):
        for cat in self.cats:
            if cat.id == cat_id:
                return cat
        return None

    def update_status(self, cat_id, new_status):
        cat = self.find_by_id(cat_id)
        if cat is not None:
            cat.status = new_status
        return cat


class PostgresCatRepository:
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
                        CREATE TABLE IF NOT EXISTS cats (
                            id INTEGER PRIMARY KEY,
                            name TEXT NOT NULL,
                            breed TEXT NOT NULL,
                            age INTEGER NOT NULL CHECK (age >= 0),
                            status TEXT NOT NULL DEFAULT 'available'
                                CHECK (status IN ('available', 'adopted')),
                            created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
                            updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
                        )
                    """)
                    # Données initiales : insérées une seule fois, jamais écrasées
                    for row in INITIAL_CATS:
                        conn.execute(
                            "INSERT INTO cats (id, name, breed, age, status) "
                            "VALUES (%s, %s, %s, %s, %s) ON CONFLICT (id) DO NOTHING",
                            row,
                        )
                print("[db] base de données prête", flush=True)
                return
            except psycopg.OperationalError as error:
                print(f"[db] base indisponible (essai {attempt}/15) : {error}", flush=True)
                time.sleep(2)
        raise RuntimeError("Impossible de se connecter à la base de données")

    def find_all(self):
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT id, name, breed, age, status FROM cats ORDER BY id"
            ).fetchall()
        return [Cat(*row) for row in rows]

    def find_by_id(self, cat_id):
        with self._connect() as conn:
            row = conn.execute(
                "SELECT id, name, breed, age, status FROM cats WHERE id = %s", (cat_id,)
            ).fetchone()
        return Cat(*row) if row else None

    def update_status(self, cat_id, new_status):
        with self._connect() as conn:
            row = conn.execute(
                "UPDATE cats SET status = %s, updated_at = now() WHERE id = %s "
                "RETURNING id, name, breed, age, status",
                (new_status, cat_id),
            ).fetchone()
        return Cat(*row) if row else None


def create_repository():
    database_url = os.environ.get("DATABASE_URL")
    if database_url:
        return PostgresCatRepository(database_url)
    return InMemoryCatRepository()
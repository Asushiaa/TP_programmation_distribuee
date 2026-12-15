# Appels REST vers Cats Service.
import os

import requests

TIMEOUT_SECONDS = 3


class CatNotFoundError(Exception):
    pass


class CatConflictError(Exception):
    pass


class CatsServiceUnavailableError(Exception):
    pass


def _cats_url():
    # local : http://localhost:5000 · Docker / Kubernetes : http://cats-service:5000
    return os.environ.get("CATS_SERVICE_URL", "http://localhost:5000")


def get_cat(cat_id):
    try:
        response = requests.get(f"{_cats_url()}/cats/{cat_id}", timeout=TIMEOUT_SECONDS)
    except requests.RequestException:
        raise CatsServiceUnavailableError()

    if response.status_code == 404:
        raise CatNotFoundError()
    if response.status_code != 200:
        raise CatsServiceUnavailableError()
    return response.json()


def adopt_cat(cat_id):
    try:
        response = requests.put(
            f"{_cats_url()}/cats/{cat_id}",
            json={"action": "adopt"},
            timeout=TIMEOUT_SECONDS,
        )
    except requests.RequestException:
        raise CatsServiceUnavailableError()

    if response.status_code == 404:
        raise CatNotFoundError()
    if response.status_code == 409:
        raise CatConflictError()
    if response.status_code != 200:
        raise CatsServiceUnavailableError()
    return response.json()
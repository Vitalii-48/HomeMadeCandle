# Є NOVA_POSHTA_API_KEY — справжній API, немає — демо-дані
from flask import current_app

from . import fake, real


def _backend():
    return real if current_app.config.get("NOVA_POSHTA_API_KEY") else fake


def search_cities(query: str) -> list:
    return _backend().search_cities(query)


def get_warehouses(city_ref: str) -> list:
    return _backend().get_warehouses(city_ref)

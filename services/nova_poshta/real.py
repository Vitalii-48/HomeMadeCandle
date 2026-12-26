import requests
from flask import current_app

API_URL = "https://api.novaposhta.ua/v2.0/json/"
REQUEST_TIMEOUT = 5


def _post(model: str, method: str, props: dict | None = None) -> list:
    payload = {
        "apiKey":           current_app.config.get("NOVA_POSHTA_API_KEY", ""),
        "modelName":        model,
        "calledMethod":     method,
        "methodProperties": props or {},
    }
    try:
        resp = requests.post(API_URL, json=payload, timeout=REQUEST_TIMEOUT)
        resp.raise_for_status()
        return resp.json().get("data", [])
    except requests.RequestException as e:
        current_app.logger.error("Нова Пошта API помилка (%s/%s): %s", model, method, e)
        return []


def search_cities(query: str) -> list:
    raw = _post("Address", "searchSettlements", {
        "CityName": query,
        "Limit":    10,
    })
    addresses = raw[0].get("Addresses", []) if raw else []
    return [{"ref": a["DeliveryCity"], "name": a["Present"]} for a in addresses]


def get_warehouses(city_ref: str) -> list:
    raw = _post("AddressGeneral", "getWarehouses", {
        "CityRef": city_ref,
        "Limit":   50,
    })
    return [{"ref": w["Ref"], "name": w["Description"]} for w in raw]

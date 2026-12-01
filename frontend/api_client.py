import base64
import os
import time
import uuid

import requests

from applog import get_logger

API_BASE_URL = os.environ.get("API_BASE_URL", "http://127.0.0.1:8000")
log = get_logger("api")


class ApiError(Exception):
    pass


def _detail(resp: requests.Response) -> str:
    try:
        detail = resp.json().get("detail")
    except ValueError:
        detail = None
    if isinstance(detail, list):  # FastAPI validation errors
        return "; ".join(d.get("msg", "Invalid input") for d in detail)
    return detail or f"Request failed ({resp.status_code})"


def _request(method: str, path: str, token: str | None = None, timeout: int = 10, **kwargs) -> requests.Response:
    """Every API call goes through here. Bodies and tokens are never logged; request_id ties the call to backend logs."""
    rid = uuid.uuid4().hex[:12]
    headers = {"x-request-id": rid}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    started = time.monotonic()
    fields = {"request_id": rid, "method": method, "path": path}
    try:
        resp = requests.request(method, f"{API_BASE_URL}{path}", headers=headers, timeout=timeout, **kwargs)
    except requests.RequestException as e:
        log.error("api call failed: no response", exc_info=True, extra={"extra_fields": {
            **fields, "error_type": type(e).__name__, "timeout_s": timeout,
            "duration_ms": int((time.monotonic() - started) * 1000)}})
        raise ApiError("Cannot reach the server. Please try again.")
    fields |= {"status": resp.status_code, "duration_ms": int((time.monotonic() - started) * 1000)}
    if resp.ok:
        log.info("api call", extra={"extra_fields": fields})
    else:
        level = log.error if resp.status_code >= 500 else log.warning
        level("api call returned error", extra={"extra_fields": {**fields, "detail": _detail(resp)[:300]}})
    return resp


def _post(path: str, payload: dict) -> dict:
    resp = _request("POST", path, json=payload)
    if not resp.ok:
        raise ApiError(_detail(resp))
    return resp.json()


def signup(email: str, password: str) -> str:
    return _post("/auth/signup", {"email": email, "password": password})["access_token"]


def login(email: str, password: str) -> str:
    return _post("/auth/login", {"email": email, "password": password})["access_token"]


def me(token: str) -> dict | None:
    resp = _request("GET", "/auth/me", token)
    return resp.json() if resp.ok else None


def _authed(method: str, path: str, token: str, timeout: int = 10, **kwargs) -> requests.Response:
    return _request(method, path, token, timeout, **kwargs)


def get_profile(token: str) -> dict | None:
    resp = _authed("GET", "/profile", token)
    if resp.status_code == 404:
        return None
    if not resp.ok:
        raise ApiError(_detail(resp))
    return resp.json()


def save_profile(token: str, profile: dict) -> dict:
    resp = _authed("PUT", "/profile", token, json=profile)
    if not resp.ok:
        raise ApiError(_detail(resp))
    return resp.json()


def _get_json(path: str, token: str, **kwargs):
    resp = _authed("GET", path, token, **kwargs)
    if not resp.ok:
        raise ApiError(_detail(resp))
    return resp.json()


def library_categories(token: str) -> list[dict]:
    return _get_json("/library/categories", token)


def library_topic(token: str, slug: str) -> dict:
    return _get_json(f"/library/topics/{slug}", token)


def exercise_groups(token: str) -> list[str]:
    return _get_json("/exercises/groups", token)


def search_exercises(token: str, q: str = "", group: str = "", phase: str = "") -> list[dict]:
    return _get_json("/exercises", token, params={"q": q, "group": group, "phase": phase})


def exercise(token: str, slug: str) -> dict:
    return _get_json(f"/exercises/{slug}", token)


def _send(method: str, path: str, token: str, **kwargs):
    resp = _authed(method, path, token, **kwargs)
    if not resp.ok:
        raise ApiError(_detail(resp))
    return resp.json() if resp.content else None


def parse_meal(token: str, text: str, image: tuple[bytes, str] | None = None) -> list[dict]:
    payload: dict = {"text": text}
    if image:
        payload["image_base64"] = base64.b64encode(image[0]).decode()
        payload["image_mime"] = image[1]
    return _send("POST", "/nutrition/parse", token, timeout=90, json=payload)["items"]


def nutrition_recent(token: str) -> list[dict]:
    return _get_json("/nutrition/recent", token)


def ai_answer(token: str, kind: str, query: str) -> dict:
    return _send("POST", "/ai/answer", token, timeout=60, json={"kind": kind, "query": query})


def chat(token: str, mode: str, message: str, history: list[dict], exercise_slug: str | None = None) -> dict:
    payload = {"mode": mode, "message": message, "history": history[-6:], "exercise_slug": exercise_slug}
    return _send("POST", "/ai/chat", token, timeout=60, json=payload)


def search_foods(token: str, q: str) -> list[dict]:
    return _get_json("/nutrition/foods", token, params={"q": q})


def save_meal(token: str, meal: dict) -> dict:
    return _send("POST", "/nutrition/meals", token, json=meal)


def nutrition_day(token: str, day: str) -> dict:
    return _get_json(f"/nutrition/days/{day}", token)


def nutrition_history(token: str) -> list[dict]:
    return _get_json("/nutrition/history", token)


def edit_item(token: str, item_id: int, grams: float | None = None, nutrients: dict | None = None) -> dict:
    payload = {k: v for k, v in {"grams": grams, "nutrients": nutrients}.items() if v is not None}
    return _send("PATCH", f"/nutrition/items/{item_id}", token, json=payload)


def delete_item(token: str, item_id: int) -> None:
    _send("DELETE", f"/nutrition/items/{item_id}", token)


def delete_account(token: str, password: str) -> None:
    _send("POST", "/account/delete", token, json={"password": password})


def ai_enabled() -> bool:
    try:
        return bool(requests.get(f"{API_BASE_URL}/status", timeout=5).json()["ai_enabled"])
    except (requests.RequestException, ValueError, KeyError) as e:
        log.warning("status check failed", extra={"extra_fields": {"error_type": type(e).__name__}})
        return True  # a failed check must not hide features; real calls still fail cleanly


def report_problem(token: str, category: str, context: str, message: str) -> None:
    _send("POST", "/reports", token, json={"category": category, "context": context, "message": message})

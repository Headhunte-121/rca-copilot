"""Free/paid plan switch: who can change it, key handling, and that the paid plan skips pacing."""
from __future__ import annotations

import pytest

from app.agent import llm_settings, model_gateway

URL = "/api/v1/settings/ai"
KEY = "gsk_test_key_0123456789abcd"


@pytest.fixture(autouse=True)
def _reset_plan():
    llm_settings.reset()
    yield
    llm_settings.reset()


def test_free_plan_is_the_default_and_is_paced(client, qp_headers):
    body = client.get(URL, headers=qp_headers).json()
    assert body["plan"] == "free" and body["has_paid_key"] is False
    assert model_gateway._limiter_for("any-model") is not None


def test_only_a_qp_can_change_the_plan(client, inv_headers):
    r = client.put(URL, json={"plan": "paid", "api_key": KEY}, headers=inv_headers)
    assert r.status_code == 403


def test_paid_plan_needs_a_key(client, qp_headers):
    r = client.put(URL, json={"plan": "paid"}, headers=qp_headers)
    assert r.status_code == 422 and r.json()["code"] == "API_KEY_REQUIRED"


def test_malformed_key_is_rejected(client, qp_headers):
    r = client.put(URL, json={"plan": "paid", "api_key": "not a key"}, headers=qp_headers)
    assert r.status_code == 422


def test_paid_plan_uses_the_key_without_pacing_and_never_returns_it(client, qp_headers):
    r = client.put(URL, json={"plan": "paid", "api_key": KEY}, headers=qp_headers)
    assert r.status_code == 200
    assert r.json() == {"plan": "paid", "has_paid_key": True, "key_hint": "abcd", "provider": "fake"}
    assert KEY not in r.text
    assert llm_settings.api_key() == KEY
    assert model_gateway._limiter_for("any-model") is None


def test_switching_back_to_free_keeps_the_key_until_cleared(client, qp_headers):
    client.put(URL, json={"plan": "paid", "api_key": KEY}, headers=qp_headers)
    body = client.put(URL, json={"plan": "free"}, headers=qp_headers).json()
    assert body["plan"] == "free" and body["has_paid_key"] is True
    assert llm_settings.api_key() != KEY
    body = client.put(URL, json={"plan": "free", "clear_key": True}, headers=qp_headers).json()
    assert body["has_paid_key"] is False

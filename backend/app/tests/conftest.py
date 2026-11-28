"""Test harness: a throwaway Postgres database, the real app, FakeLLM by default."""
from __future__ import annotations

import json
import os
from typing import Any, Dict, Iterator, List, Tuple

os.environ.update(
    APP_ENV="test", LLM_PROVIDER="fake", JWT_SECRET="test-secret-test-secret-test-secret-1234",
    DATABASE_URL="postgresql+psycopg://rca_app:rca_app@localhost:5432/rca_test",
    MIGRATION_DATABASE_URL="postgresql+psycopg://rca:rca@localhost:5432/rca_test",
    SEED_QP_EMAIL="qp@test.local", SEED_QP_PASSWORD="qp-pass-1", SEED_INVESTIGATOR_EMAIL="inv@test.local",
    SEED_INVESTIGATOR_PASSWORD="inv-pass-1", RATE_LIMIT_MESSAGES_PER_MIN="100000", STORAGE_DIR="./.test_storage",
    GROQ_API_KEY="", OCR_ENABLED="true",
)

import psycopg  # noqa: E402
import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

ADMIN_DSN = "postgresql://rca:rca@localhost:5432/rca"
OWNER_URL = "postgresql+psycopg://rca:rca@localhost:5432/rca_test"
OWNER_DSN = "postgresql://rca:rca@localhost:5432/rca_test"


def pytest_sessionstart(session):
    with psycopg.connect(ADMIN_DSN, autocommit=True) as c:
        c.execute("DROP DATABASE IF EXISTS rca_test WITH (FORCE)")
        c.execute("CREATE DATABASE rca_test")
    from scripts.init_db import main
    main()


@pytest.fixture(scope="session")
def client() -> Iterator[TestClient]:
    from app.main import app
    with TestClient(app) as c:
        yield c


@pytest.fixture(scope="session")
def qp_headers(client) -> Dict[str, str]:
    r = client.post("/api/v1/auth/login", json={"email": "qp@test.local", "password": "qp-pass-1"})
    return {"Authorization": f"Bearer {r.json()['token']}"}


@pytest.fixture(scope="session")
def inv_headers(client) -> Dict[str, str]:
    r = client.post("/api/v1/auth/login", json={"email": "inv@test.local", "password": "inv-pass-1"})
    return {"Authorization": f"Bearer {r.json()['token']}"}


@pytest.fixture(autouse=True)
def _reset_llm():
    from app.agent.model_gateway import set_llm
    set_llm(None)
    yield
    set_llm(None)


class Api:
    """Small driver over the HTTP API; every acceptance test goes through the real endpoints."""

    def __init__(self, client: TestClient, headers: Dict[str, str]):
        self.c, self.h = client, headers
        r = client.post("/api/v1/sessions", headers=headers)
        assert r.status_code == 201, r.text
        self.sid = r.json()["thread_id"]

    @property
    def base(self) -> str:
        return f"/api/v1/sessions/{self.sid}"

    def form(self) -> Dict[str, Any]:
        return self.c.get(f"{self.base}/form", headers=self.h).json()

    def send(self, message: str = "", **extra) -> List[Tuple[str, Dict[str, Any]]]:
        body = {"message": message, **extra}
        with self.c.stream("POST", f"{self.base}/messages", json=body, headers=self.h) as r:
            assert r.status_code == 200, r.read()
            return parse_sse("".join(r.iter_text()))

    def upload(self, name: str, data: bytes):
        return self.c.post(f"{self.base}/documents", files={"file": (name, data)}, headers=self.h)

    def review(self, path: str, decision: str, note: str = None):
        return self.c.post(f"{self.base}/review", json={"path": path, "decision": decision, "note": note}, headers=self.h)

    def patch(self, ops: List[Dict[str, Any]], base_version: int = None):
        version = self.form()["record"]["version"] if base_version is None else base_version
        return self.c.patch(f"{self.base}/form", json={"base_version": version, "ops": ops}, headers=self.h)

    def commit(self, password: str = "qp-pass-1", key: str = "k", base_version: int = None):
        version = self.form()["record"]["version"] if base_version is None else base_version
        from app.services.commit_service import MEANINGS
        return self.c.post(f"{self.base}/commit", headers={**self.h, "Idempotency-Key": key},
                           json={"base_version": version, "signature": {"password": password, "meaning": MEANINGS[0]}})

    def audit(self) -> List[Dict[str, Any]]:
        return self.c.get(f"{self.base}/audit", headers=self.h).json()["rows"]


def parse_sse(raw: str) -> List[Tuple[str, Dict[str, Any]]]:
    out = []
    for block in raw.split("\n\n"):
        event, data = None, None
        for line in block.splitlines():
            if line.startswith("event: "):
                event = line[7:]
            elif line.startswith("data: "):
                data = json.loads(line[6:])
        if event:
            out.append((event, data))
    return out


@pytest.fixture
def api(client, qp_headers) -> Api:
    return Api(client, qp_headers)


@pytest.fixture
def investigator(client, inv_headers) -> Api:
    return Api(client, inv_headers)


SCENARIO_A = """Incident memo - Stage-II Condensation, Block C. Report date: 2026-11-03.

During the exothermic coupling step of Atorvastatin Calcium Trihydrate (USP), batch AT-260901 in reactor GLR-204, the reaction mass reached 68 °C against a limit of 45 °C for about 38 minutes on 2026-11-02. Batch size is 450 kg. Deviation reference {ref}.

SCADA showed chilled-brine flow dropping at FT-110 during the excursion. The maintenance technician found brine control valve CV-102 sticking when it was stroked after the batch.

QC reported Related Substance A at 0.42 % against NMT 0.15 %, an OOS result. The batch was placed on QA hold in ERP and the mother liquor was segregated.
"""


_ref_counter = [100]


def scenario(ref: str = None) -> str:
    if ref is None:
        _ref_counter[0] += 1
        ref = f"DEV-2026-{_ref_counter[0]:04d}"
    return SCENARIO_A.format(ref=ref)


@pytest.fixture
def ready(api) -> Api:
    events = api.send(scenario())
    assert not [e for e in events if e[0] == "error"], events
    return api


def owner_conn():
    return psycopg.connect(OWNER_DSN, autocommit=True)

"""Preparación común: cada prueba usa una base de datos temporal y una clave de prueba."""
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

from app import database, security
from app.main import app

TEST_KEY = "clave-de-prueba"
AUTH = {"X-API-Key": TEST_KEY}


@pytest.fixture
def client(tmp_path, monkeypatch):
    """Cliente HTTP contra la app, con base de datos aislada (nunca toca monitor.db)."""
    monkeypatch.setattr(database, "DB_PATH", tmp_path / "test.db")
    monkeypatch.setattr(security, "API_KEY", TEST_KEY)
    database.init_db()
    # Sin 'with': así no arranca la tarea automática de registro
    return TestClient(app)


def add_snapshot(cpu=10.0, ram=20.0, disk=30.0, hours_ago=0.0, source="manual") -> int:
    """Inserta una medición con una antigüedad dada y devuelve su id."""
    ts = datetime.now(timezone.utc) - timedelta(hours=hours_ago)
    return database.save_snapshot(
        {"timestamp": ts.isoformat(timespec="seconds"),
         "cpu_percent": cpu, "ram_percent": ram, "disk_percent": disk},
        source,
    )

"""Historial de mediciones y autenticación por API key."""
from app import security

from tests.conftest import AUTH, add_snapshot


# --- Autenticación -----------------------------------------------------------

def test_post_sin_clave_da_401(client):
    assert client.post("/snapshots").status_code == 401


def test_post_con_clave_incorrecta_da_401(client):
    r = client.post("/snapshots", headers={"X-API-Key": "incorrecta"})
    assert r.status_code == 401


def test_post_con_clave_correcta_da_201(client):
    r = client.post("/snapshots", headers=AUTH)
    assert r.status_code == 201
    data = r.json()
    assert data["id"] >= 1
    assert "cpu_percent" in data


def test_sin_clave_configurada_el_servidor_responde_503(client, monkeypatch):
    monkeypatch.setattr(security, "API_KEY", "")
    assert client.post("/snapshots", headers=AUTH).status_code == 503


def test_delete_sin_clave_da_401_y_no_borra(client):
    sid = add_snapshot()
    assert client.delete(f"/snapshots/{sid}").status_code == 401
    assert client.get(f"/snapshots/{sid}").status_code == 200


def test_las_lecturas_son_abiertas(client):
    assert client.get("/snapshots").status_code == 200
    assert client.get("/stats").status_code == 200


# --- Lectura -----------------------------------------------------------------

def test_lista_vacia_al_inicio(client):
    assert client.get("/snapshots").json() == []


def test_lista_devuelve_lo_mas_reciente_primero(client):
    primero = add_snapshot(cpu=1)
    segundo = add_snapshot(cpu=2)
    ids = [s["id"] for s in client.get("/snapshots").json()]
    assert ids == [segundo, primero]


def test_lista_respeta_limit(client):
    for _ in range(5):
        add_snapshot()
    assert len(client.get("/snapshots?limit=2").json()) == 2


def test_limit_fuera_de_rango_da_422(client):
    assert client.get("/snapshots?limit=0").status_code == 422
    assert client.get("/snapshots?limit=101").status_code == 422


def test_obtener_una_medicion(client):
    sid = add_snapshot(cpu=42.0, ram=55.0, disk=66.0, source="auto")
    data = client.get(f"/snapshots/{sid}").json()
    assert data["cpu_percent"] == 42.0
    assert data["source"] == "auto"


def test_medicion_inexistente_da_404(client):
    assert client.get("/snapshots/9999").status_code == 404


# --- Borrado -----------------------------------------------------------------

def test_delete_con_clave_borra_y_luego_da_404(client):
    sid = add_snapshot()
    assert client.delete(f"/snapshots/{sid}", headers=AUTH).status_code == 204
    assert client.get(f"/snapshots/{sid}").status_code == 404
    assert client.delete(f"/snapshots/{sid}", headers=AUTH).status_code == 404


def test_post_guarda_en_el_historial(client):
    sid = client.post("/snapshots", headers=AUTH).json()["id"]
    guardada = client.get(f"/snapshots/{sid}").json()
    assert guardada["source"] == "manual"

"""Endpoints de estado del sistema y alertas."""
from app.routers import alerts as alerts_module


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_metrics_tiene_la_forma_esperada(client):
    data = client.get("/metrics").json()
    for campo in ("cpu_percent", "ram_percent", "disk_percent", "uptime_seconds", "timestamp"):
        assert campo in data
    assert 0 <= data["ram_percent"] <= 100


def test_system_info(client):
    data = client.get("/system/info").json()
    assert data["cpu_cores"] >= 1
    assert data["ram_total_mb"] > 0


def test_system_load(client):
    data = client.get("/system/load").json()
    assert {"load_1m", "load_5m", "load_15m", "cpu_cores"} <= data.keys()


def test_system_network(client):
    data = client.get("/system/network").json()
    assert data["bytes_sent"] >= 0 and data["bytes_recv"] >= 0


def test_processes_respeta_el_limite(client):
    r = client.get("/system/processes?limit=3")
    assert r.status_code == 200
    assert 1 <= len(r.json()) <= 3


def test_processes_ordenado_por_memoria(client):
    memoria = [p["memory_percent"] for p in client.get("/system/processes?limit=5&sort=memory").json()]
    assert memoria == sorted(memoria, reverse=True)


def test_processes_rechaza_parametros_invalidos(client):
    assert client.get("/system/processes?limit=0").status_code == 422
    assert client.get("/system/processes?limit=21").status_code == 422
    assert client.get("/system/processes?sort=otro").status_code == 422


def _fijar_metricas(monkeypatch, cpu, ram, disk):
    monkeypatch.setattr(alerts_module, "collect_metrics", lambda: {
        "cpu_percent": cpu, "ram_percent": ram, "disk_percent": disk,
        "uptime_seconds": 1, "timestamp": "2026-01-01T00:00:00+00:00"})


def test_alerts_ok_bajo_los_umbrales(client, monkeypatch):
    _fijar_metricas(monkeypatch, 10, 20, 30)
    data = client.get("/alerts").json()
    assert data["status"] == "OK"
    assert data["triggered"] == []


def test_alerts_se_activa_al_superar_un_umbral(client, monkeypatch):
    _fijar_metricas(monkeypatch, 95, 20, 30)
    data = client.get("/alerts").json()
    assert data["status"] == "ALERT"
    assert [t["metric"] for t in data["triggered"]] == ["cpu_percent"]


def test_alerts_respeta_umbrales_personalizados(client, monkeypatch):
    _fijar_metricas(monkeypatch, 50, 20, 30)
    assert client.get("/alerts?cpu=40").json()["status"] == "ALERT"
    assert client.get("/alerts?cpu=60").json()["status"] == "OK"


def test_dashboard_se_sirve_como_html(client):
    r = client.get("/dashboard")
    assert r.status_code == 200
    assert "text/html" in r.headers["content-type"]
    assert "VM-Monitor" in r.text

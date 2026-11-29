"""Estadísticas en SQL y retención de datos."""
from app import database

from tests.conftest import add_snapshot


def test_stats_sin_datos(client):
    data = client.get("/stats?hours=1").json()
    assert data["samples"] == 0
    assert data["cpu"] == {"avg": None, "max": None, "min": None}


def test_stats_calcula_promedio_maximo_y_minimo(client):
    add_snapshot(cpu=10, ram=40, disk=50)
    add_snapshot(cpu=30, ram=60, disk=50)
    data = client.get("/stats?hours=1").json()
    assert data["samples"] == 2
    assert data["cpu"] == {"avg": 20.0, "max": 30.0, "min": 10.0}
    assert data["ram"] == {"avg": 50.0, "max": 60.0, "min": 40.0}
    assert data["disk"] == {"avg": 50.0, "max": 50.0, "min": 50.0}


def test_stats_solo_cuenta_el_periodo_pedido(client):
    add_snapshot(cpu=10, hours_ago=0.5)
    add_snapshot(cpu=90, hours_ago=5)
    assert client.get("/stats?hours=1").json()["samples"] == 1
    assert client.get("/stats?hours=6").json()["samples"] == 2


def test_stats_valida_el_rango_de_horas(client):
    assert client.get("/stats?hours=0").status_code == 422
    assert client.get("/stats?hours=721").status_code == 422


def test_purge_old_borra_solo_lo_antiguo(client):
    vieja = add_snapshot(hours_ago=24 * 10)
    reciente = add_snapshot(hours_ago=1)
    borradas = database.purge_old(7)
    assert borradas == 1
    assert client.get(f"/snapshots/{vieja}").status_code == 404
    assert client.get(f"/snapshots/{reciente}").status_code == 200


def test_purge_old_sin_datos_antiguos_no_borra_nada(client):
    add_snapshot(hours_ago=1)
    assert database.purge_old(7) == 0

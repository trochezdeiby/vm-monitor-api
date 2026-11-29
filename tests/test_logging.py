"""Registro de eventos y resistencia de la tarea automática."""
import logging

from app import main as main_module

from tests.conftest import AUTH


def test_401_sin_clave_queda_registrado(client, caplog):
    with caplog.at_level(logging.WARNING, logger="app.security"):
        client.post("/snapshots")
    assert "Acceso denegado (clave ausente)" in caplog.text
    assert "POST /snapshots" in caplog.text


def test_401_con_clave_incorrecta_queda_registrado(client, caplog):
    with caplog.at_level(logging.WARNING, logger="app.security"):
        client.post("/snapshots", headers={"X-API-Key": "secreto-equivocado"})
    assert "clave incorrecta" in caplog.text
    # La clave enviada nunca debe aparecer en los registros
    assert "secreto-equivocado" not in caplog.text


def test_acceso_correcto_no_genera_advertencias(client, caplog):
    with caplog.at_level(logging.WARNING, logger="app.security"):
        client.post("/snapshots", headers=AUTH)
    assert caplog.text == ""


def test_un_fallo_en_el_registro_automatico_no_detiene_la_tarea(monkeypatch, caplog):
    def falla(*args, **kwargs):
        raise RuntimeError("base bloqueada")

    monkeypatch.setattr(main_module, "save_snapshot", falla)
    with caplog.at_level(logging.ERROR, logger="app.main"):
        main_module.safe_record()          # no debe lanzar la excepción
    assert "Falló el registro automático" in caplog.text
    assert "base bloqueada" in caplog.text


def test_la_retencion_se_registra_solo_si_borra(client, monkeypatch, caplog):
    monkeypatch.setattr(main_module, "collect_metrics", lambda: {
        "cpu_percent": 1.0, "ram_percent": 2.0, "disk_percent": 3.0,
        "uptime_seconds": 1, "timestamp": "2026-01-01T00:00:00+00:00"})
    with caplog.at_level(logging.INFO, logger="app.main"):
        main_module.record_and_purge()      # la medición de 2026-01-01 se borra
    assert "Retención: se borraron 1 mediciones" in caplog.text

"""Copia de seguridad de la base de datos."""
import sqlite3
from contextlib import closing

import pytest

from app.backup import make_backup


def _crear_base(path):
    with closing(sqlite3.connect(path)) as c, c:
        c.execute("CREATE TABLE datos (valor TEXT)")
        c.execute("INSERT INTO datos VALUES ('hola')")


def test_la_copia_contiene_los_datos(tmp_path):
    db = tmp_path / "monitor.db"
    _crear_base(db)
    copia = make_backup(db, tmp_path / "respaldos", keep=7)
    assert copia.exists()
    with closing(sqlite3.connect(copia)) as c:
        assert c.execute("SELECT valor FROM datos").fetchone()[0] == "hola"


def test_no_deja_archivos_temporales(tmp_path):
    db = tmp_path / "monitor.db"
    _crear_base(db)
    make_backup(db, tmp_path / "respaldos", keep=7)
    assert list((tmp_path / "respaldos").glob("*.tmp")) == []


def test_conserva_solo_las_copias_mas_recientes(tmp_path):
    db = tmp_path / "monitor.db"
    _crear_base(db)
    destino = tmp_path / "respaldos"
    destino.mkdir()
    for dia in ("20260101", "20260102", "20260103"):
        (destino / f"monitor-{dia}-030000.db").write_bytes(b"x")
    nueva = make_backup(db, destino, keep=2)
    nombres = sorted(p.name for p in destino.glob("monitor-*.db"))
    assert len(nombres) == 2
    assert nueva.name in nombres
    assert "monitor-20260101-030000.db" not in nombres


def test_falla_si_la_base_no_existe(tmp_path):
    with pytest.raises(FileNotFoundError):
        make_backup(tmp_path / "no-existe.db", tmp_path / "respaldos")

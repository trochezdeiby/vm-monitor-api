"""Copia de seguridad de monitor.db.

Se ejecuta con:  python -m app.backup
Usa la API de respaldo de SQLite, que es segura aunque la base se esté
escribiendo (copiar el archivo con `cp` podría dejar una copia corrupta).
"""
import logging
import sqlite3
from contextlib import closing
from datetime import datetime
from pathlib import Path

from app.config import BACKUP_DIR, BACKUP_KEEP, DB_PATH
from app.logging_config import setup_logging

logger = logging.getLogger(__name__)

PREFIX = "monitor-"


def _rotate(dest_dir: Path, keep: int) -> int:
    """Borra las copias más antiguas y deja solo las 'keep' más recientes."""
    copias = sorted(dest_dir.glob(f"{PREFIX}*.db"))  # el nombre lleva la fecha
    sobrantes = copias[:-max(keep, 1)]
    for f in sobrantes:
        f.unlink()
    return len(sobrantes)


def make_backup(db_path=DB_PATH, dest_dir=BACKUP_DIR, keep=BACKUP_KEEP) -> Path:
    """Crea una copia verificada de la base y devuelve su ruta."""
    db_path, dest_dir = Path(db_path), Path(dest_dir)
    if not db_path.exists():
        raise FileNotFoundError(f"No existe la base de datos: {db_path}")
    dest_dir.mkdir(parents=True, exist_ok=True)

    target = dest_dir / f"{PREFIX}{datetime.now():%Y%m%d-%H%M%S}.db"
    tmp = target.with_suffix(".tmp")
    try:
        with closing(sqlite3.connect(db_path)) as src, \
                closing(sqlite3.connect(tmp)) as dst:
            src.backup(dst)
        with closing(sqlite3.connect(tmp)) as check:
            resultado = check.execute("PRAGMA integrity_check").fetchone()[0]
        if resultado != "ok":
            raise RuntimeError(f"La copia no pasó la verificación: {resultado}")
        tmp.replace(target)        # solo queda visible si salió bien
    finally:
        tmp.unlink(missing_ok=True)

    borradas = _rotate(dest_dir, keep)
    logger.info("Copia de seguridad creada: %s (%s KB); copias antiguas borradas: %s",
                target, target.stat().st_size // 1024, borradas)
    return target


def main() -> None:
    setup_logging()
    try:
        make_backup()
    except Exception:
        logger.exception("Falló la copia de seguridad")
        raise SystemExit(1)        # systemd marcará la ejecución como fallida


if __name__ == "__main__":
    main()

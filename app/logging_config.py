"""Configuración del registro (logging).

Los mensajes salen por stdout: systemd los recoge y se leen con
`journalctl -u vm-monitor`. journald ya agrega la fecha y la hora,
por eso el formato no las incluye.
"""
import logging
import sys

from app.config import LOG_LEVEL


def setup_logging() -> None:
    logging.basicConfig(
        level=LOG_LEVEL,
        format="%(levelname)s %(name)s: %(message)s",
        stream=sys.stdout,
    )

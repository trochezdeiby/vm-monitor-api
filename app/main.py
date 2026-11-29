"""
VM-Monitor API
Punto de entrada: arma la aplicación y lanza la tarea de registro automático.
"""
import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app import config
from app.config import AUTO_INTERVAL_SECONDS, RETENTION_DAYS
from app.database import init_db, purge_old, save_snapshot
from app.logging_config import setup_logging
from app.metrics import collect_metrics
from app.routers import alerts, snapshots, stats, system, dashboard

setup_logging()
logger = logging.getLogger(__name__)


def record_and_purge() -> None:
    """Guarda una medición automática y borra las que superen la retención."""
    snapshot_id = save_snapshot(collect_metrics(), "auto")
    logger.debug("Medición automática guardada (id=%s)", snapshot_id)
    purged = purge_old(RETENTION_DAYS)
    if purged:
        logger.info("Retención: se borraron %s mediciones de más de %s días",
                    purged, RETENTION_DAYS)


def safe_record() -> None:
    """Ejecuta record_and_purge sin dejar que un fallo detenga la tarea.

    Sin esto, una sola excepción (por ejemplo, la base bloqueada un instante)
    mataría el registro automático en silencio hasta el próximo reinicio.
    """
    try:
        record_and_purge()
    except Exception:
        logger.exception("Falló el registro automático; se reintenta en %s s",
                         AUTO_INTERVAL_SECONDS)


async def auto_recorder() -> None:
    """Ejecuta safe_record cada AUTO_INTERVAL_SECONDS mientras el servicio vive."""
    while True:
        await asyncio.sleep(AUTO_INTERVAL_SECONDS)
        # to_thread evita bloquear el servidor mientras se mide la CPU
        await asyncio.to_thread(safe_record)


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()                                    # al arrancar
    logger.info("Servicio iniciado: registro cada %s s, retención %s días, "
                "API key %s", AUTO_INTERVAL_SECONDS, RETENTION_DAYS,
                "configurada" if config.API_KEY else "NO configurada")
    task = asyncio.create_task(auto_recorder())
    yield
    task.cancel()                                # al apagar
    logger.info("Servicio detenido")


app = FastAPI(
    title="VM-Monitor API",
    description="Monitoreo de recursos de un servidor Linux Mint en VirtualBox",
    version="2.2.0",
    lifespan=lifespan,
)

app.include_router(system.router)
app.include_router(snapshots.router)
app.include_router(alerts.router)
app.include_router(stats.router)
app.include_router(dashboard.router)

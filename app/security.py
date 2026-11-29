"""Autenticación por API key (encabezado X-API-Key)."""
import logging
import secrets

from fastapi import HTTPException, Request, Security
from fastapi.security import APIKeyHeader

from app.config import API_KEY

logger = logging.getLogger(__name__)

api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


def _origin(request: Request) -> str:
    """Quién y qué pidió, para el registro (nunca se registra la clave)."""
    host = request.client.host if request.client else "desconocido"
    return f"{request.method} {request.url.path} desde {host}"


def require_api_key(request: Request,
                    key: str | None = Security(api_key_header)) -> None:
    """Dependencia: bloquea la petición si la clave falta o es incorrecta."""
    if not API_KEY:
        logger.error("API key no configurada en el servidor; rechazada: %s",
                     _origin(request))
        raise HTTPException(status_code=503,
                            detail="API key no configurada en el servidor")
    # compare_digest evita ataques de temporización al comparar claves
    if key is None or not secrets.compare_digest(key.encode(), API_KEY.encode()):
        logger.warning("Acceso denegado (clave %s): %s",
                       "ausente" if key is None else "incorrecta", _origin(request))
        raise HTTPException(status_code=401, detail="API key inválida o ausente")

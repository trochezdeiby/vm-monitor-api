#!/usr/bin/env bash
# VM-Monitor: reglas del firewall (UFW).
# Origen en el repositorio: deploy/ufw-setup.sh
# Uso (en la VM):  sudo bash deploy/ufw-setup.sh
#
# Orden deliberado: primero se permite SSH y solo al final se activa el
# firewall, para no quedarse sin acceso a la VM.
# Se puede ejecutar varias veces: UFW no duplica reglas que ya existen.
set -euo pipefail

if [ "$(id -u)" -ne 0 ]; then
    echo "Ejecuta este script con sudo." >&2
    exit 1
fi

# 1. Políticas por defecto: se bloquea lo que entra, se permite lo que sale.
ufw default deny incoming
ufw default allow outgoing

# 2. SSH primero.
ufw allow 22/tcp comment 'SSH'

# 3. Nginx (proxy inverso).
ufw allow 80/tcp comment 'Nginx proxy inverso'

# 4. API directa (Uvicorn). Decisión actual: se mantiene abierta.
#    Limitación: por aquí se salta el límite de peticiones y la lista de
#    rutas de Nginx. Para cerrarla: Uvicorn con --host 127.0.0.1, quitar
#    esta regla y el reenvío 8000 de VirtualBox.
ufw allow 8000/tcp comment 'API directa Uvicorn'

# 5. Comprobación de seguridad: sin la regla de SSH no se activa nada.
if ! ufw show added | grep -q '22/tcp'; then
    echo "ERROR: falta la regla de SSH; no se activa el firewall." >&2
    exit 1
fi

ufw logging low
ufw --force enable
ufw status verbose
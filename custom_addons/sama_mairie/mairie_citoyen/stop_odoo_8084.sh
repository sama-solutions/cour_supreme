#!/bin/bash
# Stopper uniquement les processus Odoo qui tournent sur le port 8084

PORT="8084"
MODULE_PATH="/home/grand-as/psagsn/custom_addons/mairie_citoyen"
LOG_DIR="$MODULE_PATH/scripts_temp/logs"

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

log_info() { echo -e "${GREEN}[INFO]${NC} $1"; }
log_warn() { echo -e "${YELLOW}[WARN]${NC} $1"; }
log_err() { echo -e "${RED}[ERROR]${NC} $1"; }

log_info "Arrêt des processus Odoo sur le port $PORT..."
# Tuer les processus odoo avec param --http-port=8084
pkill -f "odoo.*--http-port=$PORT" && log_info "Processus Odoo arrêtés" || log_warn "Aucun processus Odoo direct détecté"

# Vérifier si le port reste occupé et le libérer au besoin
if lsof -i :$PORT > /dev/null 2>&1; then
  log_warn "Le port $PORT est encore occupé, libération forcée..."
  fuser -k $PORT/tcp || true
fi

# Tuer d'éventuels PIDs enregistrés
if [ -d "$LOG_DIR" ]; then
  for pidfile in "$LOG_DIR"/*.pid; do
    [ -f "$pidfile" ] || continue
    PID=$(cat "$pidfile" 2>/dev/null || echo "")
    if [ -n "$PID" ] && ps -p $PID > /dev/null 2>&1; then
      log_info "Kill PID $PID (depuis $(basename "$pidfile"))"
      kill $PID || true
    fi
    rm -f "$pidfile"
  done
fi

log_info "Vérification finale du port..."
if lsof -i :$PORT > /dev/null 2>&1; then
  log_warn "Le port $PORT reste utilisé. Vérifiez les autres services."
else
  log_info "Port $PORT libéré."
fi

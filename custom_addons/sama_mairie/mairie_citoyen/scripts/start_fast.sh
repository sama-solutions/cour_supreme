#!/bin/bash

# Script de démarrage ultra-rapide avec configuration pré-optimisée

set -e

# Configuration
ODOO_PATH="/var/odoo/odoo18"
VENV_PATH="/home/grand-as/odoo-venv"
PORT="8088"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CONFIG_FILE="$SCRIPT_DIR/odoo_optimized.conf"

# Couleurs
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

log() {
    echo -e "[$(date '+%H:%M:%S')] $1"
}

echo "=========================================="
echo "  DÉMARRAGE ULTRA-RAPIDE ODOO"
echo "=========================================="

# 1. Arrêt rapide
log "${YELLOW}Arrêt des processus existants...${NC}"
fuser -k ${PORT}/tcp 2>/dev/null || true

# 2. Activation environnement
log "${BLUE}Activation environnement...${NC}"
source "$VENV_PATH/bin/activate"

# 3. Création logs
mkdir -p scripts_temp/logs

# 4. Démarrage avec configuration optimisée
LOG_FILE="scripts_temp/logs/odoo_fast_$(date +%H%M%S).log"

log "${GREEN}Démarrage serveur...${NC}"

nohup python "$ODOO_PATH/odoo-bin" \
    --config="$CONFIG_FILE" \
    > "$LOG_FILE" 2>&1 &

SERVER_PID=$!
echo $SERVER_PID > scripts_temp/odoo_server.pid

log "${GREEN}✅ PID: $SERVER_PID${NC}"

# 5. Attente rapide (15 secondes max)
log "${YELLOW}Attente démarrage...${NC}"
for i in {1..15}; do
    if curl -s --connect-timeout 1 "http://localhost:$PORT" >/dev/null 2>&1; then
        log "${GREEN}✅ Serveur prêt en ${i}s !${NC}"
        break
    fi
    if ! kill -0 $SERVER_PID 2>/dev/null; then
        log "❌ Processus arrêté"
        tail -5 "$LOG_FILE"
        exit 1
    fi
    echo -n "."
    sleep 1
done

echo ""
echo "=========================================="
echo -e "🚀 ${GREEN}SERVEUR PRÊT !${NC}"
echo -e "🌐 ${BLUE}http://localhost:$PORT${NC}"
echo -e "🔑 ${YELLOW}admin / admin${NC}"
echo -e "📋 PID: $SERVER_PID"
echo "=========================================="
#!/bin/bash

# Script d'arrêt Odoo pour tests du module mairie_citoyen
# Port dédié: 8083

set -e

# Configuration
PORT="8083"
LOG_DIR="./scripts/logs"

# Couleurs pour les messages
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo -e "${BLUE}=== Script d'arrêt Odoo - Module Mairie Citoyen ===${NC}"

# Fonction pour afficher les messages
log_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

log_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# 1. Arrêter le processus via PID si disponible
if [ -f "$LOG_DIR/odoo.pid" ]; then
    PID=$(cat "$LOG_DIR/odoo.pid")
    log_info "Arrêt du processus Odoo (PID: $PID)..."
    kill $PID 2>/dev/null || true
    rm -f "$LOG_DIR/odoo.pid"
    sleep 2
fi

# 2. Arrêter tous les processus Odoo sur notre port
log_info "Arrêt des processus Odoo sur le port $PORT..."
pkill -f "odoo.*--http-port=$PORT" || true
sleep 2

# 3. Vérifier et libérer le port si nécessaire
if lsof -i :$PORT > /dev/null 2>&1; then
    log_warning "Le port $PORT est encore utilisé. Libération forcée..."
    fuser -k $PORT/tcp || true
    sleep 2
fi

# 4. Vérification finale
if lsof -i :$PORT > /dev/null 2>&1; then
    log_error "Impossible de libérer le port $PORT"
    exit 1
else
    log_info "Port $PORT libéré avec succès"
fi

log_info "=== Arrêt terminé ==="
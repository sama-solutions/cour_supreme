#!/bin/bash

# Script d'arrêt Odoo pour tests du module mairie_citoyen
# Port dédié: 8081

set -e

# Configuration
PORT="8081"
LOG_DIR="./scripts_temp/logs"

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
    sleep 3
fi

# 2. Arrêter le processus d'initialisation si disponible
if [ -f "$LOG_DIR/odoo_init.pid" ]; then
    PID=$(cat "$LOG_DIR/odoo_init.pid")
    log_info "Arrêt du processus d'initialisation Odoo (PID: $PID)..."
    kill $PID 2>/dev/null || true
    rm -f "$LOG_DIR/odoo_init.pid"
    sleep 2
fi

# 3. Arrêter tous les processus Odoo sur notre port
log_info "Arrêt des processus Odoo sur le port $PORT..."
pkill -f "odoo.*--http-port=$PORT" || true
sleep 3

# 4. Vérifier et libérer le port si nécessaire
log_info "Vérification et libération du port $PORT..."
for i in {1..5}; do
    if lsof -i :$PORT > /dev/null 2>&1; then
        PID_BLOCKING=$(lsof -t -i :$PORT)
        log_warning "Port $PORT toujours utilisé par le PID $PID_BLOCKING. Tentative d'arrêt n°$i..."
        kill -15 $PID_BLOCKING || true # TERM
        sleep 2
        if lsof -i :$PORT > /dev/null 2>&1; then
            kill -9 $PID_BLOCKING || true # KILL
            sleep 1
        fi
    else
        log_info "Port $PORT libéré avec succès."
        break
    fi
done

# 5. Vérification finale
if lsof -i :$PORT > /dev/null 2>&1; then
    log_error "Impossible de libérer le port $PORT après plusieurs tentatives."
    lsof -i :$PORT
    exit 1
else
    log_info "Port $PORT est maintenant libre."
fi

log_info "=== Arrêt terminé ==="
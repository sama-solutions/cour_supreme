#!/bin/bash

# Script de développement rapide pour le module mairie_citoyen
# Met à jour le module sans réinstaller la base de données
# Port: 8081

set -e

# Configuration
ODOO_PATH="/var/odoo/odoo18"
VENV_PATH="/home/grand-as/odoo-venv"
MODULE_PATH="/home/grand-as/psagsn/custom_addons/mairie_citoyen"
DB_NAME="mairie_citoyen_test_8081"
DB_USER="odoo"
DB_PASSWORD="odoo"
PORT="8081"
LOG_DIR="$MODULE_PATH/scripts_temp/logs"

# Couleurs pour les messages
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo -e "${BLUE}=== Démarrage Rapide (Développement) - Module Mairie Citoyen ===${NC}"
echo -e "${BLUE}Port: $PORT | Base: $DB_NAME${NC}"
echo ""

# Fonction pour afficher les messages
log_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

# 1. Arrêter le serveur existant
log_info "Arrêt du serveur Odoo sur le port $PORT..."
./stop_odoo_8081.sh

# 2. Activer l'environnement virtuel
log_info "Activation de l'environnement virtuel..."
source "$VENV_PATH/bin/activate"

# 3. Démarrer Odoo avec mise à jour du module
log_info "Démarrage d'Odoo et mise à jour du module..."
cd "$ODOO_PATH"

python3 odoo-bin \
    --addons-path="$ODOO_PATH/addons,$MODULE_PATH,$MODULE_PATH/../" \
    --database="$DB_NAME" \
    --db_user="$DB_USER" \
    --db_password="$DB_PASSWORD" \
    --http-port="$PORT" \
    --update="mairie_citoyen,mairie_services_citoyens" \
    --log-level=info \
    --logfile="$LOG_DIR/odoo_dev.log" &

ODOO_PID=$!
echo $ODOO_PID > "$LOG_DIR/odoo.pid"

log_info "Odoo démarré avec PID: $ODOO_PID"
log_info "URL d'accès: http://localhost:$PORT"

echo ""
echo -e "${GREEN}🎉 Serveur démarré avec mise à jour ! 🎉${NC}"

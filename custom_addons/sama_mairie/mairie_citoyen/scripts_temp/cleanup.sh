#!/bin/bash

# Script de nettoyage des fichiers temporaires
# Module mairie_citoyen

# Configuration
SCRIPT_DIR="$(dirname "$0")"
LOG_DIR="$SCRIPT_DIR/logs"

# Couleurs
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

echo -e "${BLUE}=== Nettoyage des fichiers temporaires ===${NC}"

# Fonction pour afficher les messages
log_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

log_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

# Arrêter les processus Odoo sur le port 8081
log_info "Arrêt des processus Odoo sur le port 8081..."
pkill -f "odoo.*--http-port=8081" || true

# Nettoyer les logs
if [ -d "$LOG_DIR" ]; then
    log_info "Nettoyage des logs..."
    rm -f "$LOG_DIR"/*.log
    rm -f "$LOG_DIR"/*.pid
    rm -f "$LOG_DIR"/*.conf
    log_info "Logs nettoyés"
else
    log_warning "Dossier de logs non trouvé"
fi

# Supprimer la base de données de test
log_info "Suppression de la base de données de test..."
PGPASSWORD=odoo dropdb -h localhost -U odoo --if-exists mairie_citoyen_test_8081

log_info "Nettoyage terminé"
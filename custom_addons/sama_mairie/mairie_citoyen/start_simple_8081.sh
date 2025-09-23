#!/bin/bash

# Script de démarrage simple Odoo pour le module mairie_citoyen
# Port dédié: 8081
# Utilise la base de données existante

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

echo -e "${BLUE}=== Démarrage Simple Odoo - Module Mairie Citoyen ===${NC}"
echo -e "${BLUE}Port: $PORT${NC}"
echo -e "${BLUE}Base de données: $DB_NAME${NC}"
echo ""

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

# Créer le dossier de logs s'il n'existe pas
mkdir -p "$LOG_DIR"

# 1. Arrêter les processus Odoo sur notre port
log_info "Arrêt des processus Odoo sur le port $PORT..."
pkill -f "odoo.*--http-port=$PORT" || true
sleep 3

# Vérifier qu'aucun processus n'utilise encore le port
if lsof -i :$PORT > /dev/null 2>&1; then
    log_warning "Le port $PORT est encore utilisé. Tentative de libération forcée..."
    fuser -k $PORT/tcp || true
    sleep 3
fi

# 2. Activer l'environnement virtuel
log_info "Activation de l'environnement virtuel..."
source "$VENV_PATH/bin/activate"

# 3. Vérifier la connexion PostgreSQL
log_info "Vérification de la connexion PostgreSQL..."
if ! PGPASSWORD=$DB_PASSWORD psql -h localhost -U $DB_USER -d postgres -c "SELECT 1;" > /dev/null 2>&1; then
    log_error "Impossible de se connecter à PostgreSQL avec l'utilisateur $DB_USER"
    exit 1
fi

# 4. Vérifier si la base de données existe
if PGPASSWORD=$DB_PASSWORD psql -h localhost -U $DB_USER -lqt | cut -d \| -f 1 | grep -qw $DB_NAME; then
    log_info "Base de données $DB_NAME trouvée"
else
    log_error "Base de données $DB_NAME non trouvée. Utilisez start_odoo_8081.sh pour la créer."
    exit 1
fi

# 5. Démarrer Odoo en mode serveur
log_info "Démarrage d'Odoo en mode serveur..."
echo -e "${YELLOW}Logs disponibles dans: $LOG_DIR/odoo_simple.log${NC}"

cd "$ODOO_PATH"

python3 odoo-bin \
    --addons-path="$ODOO_PATH/addons,$MODULE_PATH,$MODULE_PATH/../" \
    --database="$DB_NAME" \
    --db_user="$DB_USER" \
    --db_password="$DB_PASSWORD" \
    --http-port="$PORT" \
    --log-level=info \
    --logfile="$LOG_DIR/odoo_simple.log" \
    --dev=reload,qweb,werkzeug,xml &

ODOO_PID=$!
echo $ODOO_PID > "$LOG_DIR/odoo_simple.pid"

log_info "Odoo démarré avec PID: $ODOO_PID"
log_info "URL d'accès: http://localhost:$PORT"
log_info "Base de données: $DB_NAME"

# 6. Attendre que le serveur soit prêt
log_info "Attente du démarrage du serveur..."
for i in {1..30}; do
    if curl -s http://localhost:$PORT > /dev/null 2>&1; then
        log_info "Serveur prêt !"
        break
    fi
    echo -n "."
    sleep 2
done

echo ""
log_info "=== Démarrage terminé ==="
log_info "Pour voir les logs en temps réel: tail -f $LOG_DIR/odoo_simple.log"
log_info "Pour arrêter le serveur: ./stop_odoo_8081.sh"

# 7. Afficher les statistiques de la base de données
echo ""
echo -e "${BLUE}=== Statistiques de la base de données ===${NC}"
CITOYEN_COUNT=$(PGPASSWORD=$DB_PASSWORD psql -h localhost -U $DB_USER -d $DB_NAME -t -c "SELECT count(*) FROM mairie_citoyen;" 2>/dev/null | xargs)
CARTE_COUNT=$(PGPASSWORD=$DB_PASSWORD psql -h localhost -U $DB_USER -d $DB_NAME -t -c "SELECT count(*) FROM mairie_carte;" 2>/dev/null | xargs)
echo "Citoyens: $CITOYEN_COUNT"
echo "Cartes: $CARTE_COUNT"
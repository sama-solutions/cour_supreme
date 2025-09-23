#!/bin/bash

# Script de démarrage Odoo pour tests du module mairie_citoyen
# Port dédié: 8081
# Base de données: mairie_citoyen_test_8081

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

echo -e "${BLUE}=== Script de démarrage Odoo - Module Mairie Citoyen ===${NC}"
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

# 4. Supprimer la base de données existante si elle existe
log_info "Suppression de la base de données existante (si elle existe)..."
PGPASSWORD=$DB_PASSWORD dropdb -h localhost -U $DB_USER --if-exists $DB_NAME

# 5. Créer une nouvelle base de données
log_info "Création de la nouvelle base de données $DB_NAME..."
PGPASSWORD=$DB_PASSWORD createdb -h localhost -U $DB_USER $DB_NAME

# 6. Vérifier les dépendances Python
log_info "Vérification des dépendances Python..."
pip install qrcode[pil] pillow phonenumbers > /dev/null 2>&1 || log_warning "Impossible d'installer qrcode/pillow/phonenumbers"

# 7. Démarrer Odoo avec installation du module
log_info "Démarrage d'Odoo avec installation du module..."
echo -e "${YELLOW}Logs disponibles dans: $LOG_DIR/odoo_startup.log${NC}"

cd "$ODOO_PATH"

# Créer le fichier de configuration temporaire
cat > "$LOG_DIR/odoo.conf" << EOF
[options]
addons_path = $ODOO_PATH/addons,$MODULE_PATH,$MODULE_PATH/../
db_user = $DB_USER
db_password = $DB_PASSWORD
http_port = $PORT
logfile = $LOG_DIR/odoo_startup.log
log_level = info
dev = reload,qweb,werkzeug,xml
EOF

python3 odoo-bin \
    --config="$LOG_DIR/odoo.conf" \
    --database="$DB_NAME" \
    --init="mairie_citoyen" \
    --stop-after-init &

ODOO_PID=$!
echo $ODOO_PID > "$LOG_DIR/odoo_init.pid"

log_info "Initialisation Odoo avec PID: $ODOO_PID"

# Attendre la fin de l'initialisation
wait $ODOO_PID
INIT_EXIT_CODE=$?

if [ $INIT_EXIT_CODE -eq 0 ]; then
    log_info "Initialisation terminée avec succès"
else
    log_error "Erreur lors de l'initialisation (code: $INIT_EXIT_CODE)"
    echo -e "${RED}=== Dernières lignes du log d'erreur ===${NC}"
    tail -n 20 "$LOG_DIR/odoo_startup.log" 2>/dev/null || echo "Logs pas disponibles"
    exit 1
fi

# 8. Démarrer Odoo en mode serveur
log_info "Démarrage d'Odoo en mode serveur..."

python3 odoo-bin \
    --config="$LOG_DIR/odoo.conf" \
    --database="$DB_NAME" &

ODOO_PID=$!
echo $ODOO_PID > "$LOG_DIR/odoo.pid"

log_info "Odoo démarré avec PID: $ODOO_PID"
log_info "URL d'accès: http://localhost:$PORT"
log_info "Base de données: $DB_NAME"

# 9. Attendre que le serveur soit prêt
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
log_info "Pour voir les logs en temps réel: tail -f $LOG_DIR/odoo_startup.log"
log_info "Pour arrêter le serveur: ./stop_odoo_8081.sh"

# 10. Afficher les dernières lignes du log
echo ""
echo -e "${BLUE}=== Dernières lignes du log ===${NC}"
tail -n 20 "$LOG_DIR/odoo_startup.log" 2>/dev/null || echo "Logs pas encore disponibles"

# 11. Vérifier l'installation du module
echo ""
echo -e "${BLUE}=== Vérification de l'installation du module ===${NC}"
if grep -q "mairie_citoyen.*installed" "$LOG_DIR/odoo_startup.log" 2>/dev/null; then
    log_info "Module mairie_citoyen installé avec succès"
else
    log_warning "Installation du module non confirmée - vérifiez les logs"
fi
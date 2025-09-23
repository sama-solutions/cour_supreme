#!/bin/bash

# Script de démarrage Odoo pour le module mairie_citoyen (idempotent)
# - Ne réinstalle PAS la base si elle existe déjà
# - Crée et installe le module uniquement si la base est absente
# Options:
#   reinit  -> force la recréation de la base et réinstallation du module
#   update  -> met à jour le module (-u) avant de démarrer

set -e

# Configuration
ODOO_PATH="/var/odoo/odoo18"
VENV_PATH="/home/grand-as/odoo-venv"
MODULE_PATH="/home/grand-as/psagsn/custom_addons/mairie_citoyen"
DB_NAME="mairie_citoyen_test_8084"
DB_USER="odoo"
DB_PASSWORD="odoo"
PORT="8084"
LOG_DIR="$MODULE_PATH/scripts_temp/logs"

# Couleurs pour les messages
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

log_info() { echo -e "${GREEN}[INFO]${NC} $1"; }
log_warn() { echo -e "${YELLOW}[WARNING]${NC} $1"; }
log_err() { echo -e "${RED}[ERROR]${NC} $1"; }

mkdir -p "$LOG_DIR"

MODE="${1:-}"

# 1. Stopper les processus sur le port
"$MODULE_PATH/stop_odoo_8084.sh" || true
sleep 1

# 2. Activer le venv
log_info "Activation de l'environnement virtuel..."
source "$VENV_PATH/bin/activate"

# 3. Vérifier PostgreSQL
log_info "Vérification de la connexion PostgreSQL..."
if ! PGPASSWORD=$DB_PASSWORD psql -h localhost -U $DB_USER -d postgres -c "SELECT 1;" > /dev/null 2>&1; then
    log_err "Impossible de se connecter à PostgreSQL avec l'utilisateur $DB_USER"
    exit 1
fi

# 4. Vérifier l'existence de la base
DB_EXISTS=false
if PGPASSWORD=$DB_PASSWORD psql -h localhost -U $DB_USER -lqt | cut -d '|' -f1 | grep -qw "$DB_NAME"; then
  DB_EXISTS=true
fi

# 5. Dépendances Python minimales (silencieux)
log_info "Vérification des dépendances Python (qrcode/pillow)..."
pip install -q qrcode[pil] pillow || log_warn "Installation qrcode/pillow non critique échouée"

cd "$ODOO_PATH"

# 6. Recréation optionnelle de la base
if [ "$MODE" = "reinit" ]; then
  log_warn "Mode reinit: suppression et recréation de la base $DB_NAME"
  PGPASSWORD=$DB_PASSWORD dropdb -h localhost -U $DB_USER --if-exists $DB_NAME || true
  PGPASSWORD=$DB_PASSWORD createdb -h localhost -U $DB_USER $DB_NAME
  DB_EXISTS=false
fi

# 7. Si la base n'existe pas, la créer puis installer le module
if [ "$DB_EXISTS" = false ]; then
  log_info "Création de la base $DB_NAME et installation du module mairie_citoyen..."
  PGPASSWORD=$DB_PASSWORD createdb -h localhost -U $DB_USER $DB_NAME || true
  python3 odoo-bin \
    --addons-path="$ODOO_PATH/addons,$MODULE_PATH/../" \
    --database="$DB_NAME" \
    --db_user="$DB_USER" \
    --db_password="$DB_PASSWORD" \
    --http-port="$PORT" \
    --init="mairie_citoyen" \
    --log-level=info \
    --logfile="$LOG_DIR/odoo_startup.log" \
    --stop-after-init || true
else
  log_info "Base existante détectée: $DB_NAME (pas de réinstallation)"
  if [ "$MODE" = "update" ]; then
    log_info "Mise à jour du module mairie_citoyen (-u)"
    python3 odoo-bin \
      --addons-path="$ODOO_PATH/addons,$MODULE_PATH/../" \
      --database="$DB_NAME" \
      --db_user="$DB_USER" \
      --db_password="$DB_PASSWORD" \
      --http-port="$PORT" \
      --update="mairie_citoyen" \
      --log-level=info \
      --logfile="$LOG_DIR/odoo_update.log" \
      --stop-after-init || true
  fi
fi

# 8. Démarrage Odoo en mode serveur
log_info "Démarrage d'Odoo en mode serveur..."
python3 odoo-bin \
  --addons-path="$ODOO_PATH/addons,$MODULE_PATH/../" \
  --database="$DB_NAME" \
  --db_user="$DB_USER" \
  --db_password="$DB_PASSWORD" \
  --http-port="$PORT" \
  --log-level=info \
  --logfile="$LOG_DIR/odoo_runtime.log" \
  --dev=reload,qweb,werkzeug,xml &

ODOO_PID=$!
echo $ODOO_PID > "$LOG_DIR/odoo.pid"

log_info "Odoo démarré avec PID: $ODOO_PID"
log_info "URL d'accès: http://localhost:$PORT"
log_info "Base de données: $DB_NAME"

# 9. Attendre la disponibilité du serveur
for i in {1..30}; do
  if curl -s http://localhost:$PORT > /dev/null 2>&1; then
    log_info "Serveur prêt !"
    break
  fi
  echo -n "."; sleep 2
done

echo ""
log_info "Démarrage terminé. Logs: $LOG_DIR/odoo_runtime.log"

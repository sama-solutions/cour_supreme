#!/bin/bash
# Démarrage de test sur port 8084 avec création de base et installation de modules CE
# Usage: ./scripts/start_test_8084.sh module1 [module2 ...]
# Exemple: ./scripts/start_test_8084.sh mairie_services_citoyens mairie_urbanisme

set -euo pipefail

# Configuration
ODOO_PATH="/var/odoo/odoo18"
VENV_PATH="/home/grand-as/odoo-venv"
MODULE_PATH="/home/grand-as/psagsn/custom_addons/mairie_citoyen"
DB_NAME="mairie_citoyen_test_8084"
DB_USER="odoo"
DB_PASSWORD="odoo"
PORT="8084"
LOG_DIR="$MODULE_PATH/scripts_temp/logs"

# Modules de base CE sûrs
BASE_MODULES=(base mail contacts portal)

RED='\033[0;31m'; GREEN='\033[0;32m'; YELLOW='\033[1;33m'; BLUE='\033[0;34m'; NC='\033[0m'
log(){ echo -e "$1"; }
info(){ log "${GREEN}[INFO]${NC} $1"; }
warn(){ log "${YELLOW}[WARN]${NC} $1"; }
err(){ log "${RED}[ERROR]${NC} $1"; }

mkdir -p "$LOG_DIR"

if [ $# -lt 1 ]; then
  warn "Aucun module spécifique fourni. Seuls les modules CE de base seront installés."
fi

# 1. Arrêter uniquement les processus Odoo sur le port 8084
info "Arrêt des processus Odoo sur le port $PORT..."
pkill -f "odoo.*--http-port=$PORT" 2>/dev/null || true
sleep 2
if lsof -i :$PORT >/dev/null 2>&1; then
  warn "Port $PORT occupé, libération forcée..."
  fuser -k $PORT/tcp || true
  sleep 1
fi

# 2. Activer le venv
info "Activation de l'environnement virtuel..."
source "$VENV_PATH/bin/activate"

# 3. Vérifier Postgres
info "Vérification PostgreSQL..."
if ! PGPASSWORD=$DB_PASSWORD psql -h localhost -U $DB_USER -d postgres -c "SELECT 1;" >/dev/null 2>&1; then
  err "Connexion PostgreSQL échouée (user=$DB_USER)"; exit 1
fi

# 4. Recréation de la base
info "Recréation de la base $DB_NAME..."
PGPASSWORD=$DB_PASSWORD dropdb -h localhost -U $DB_USER --if-exists "$DB_NAME" || true
PGPASSWORD=$DB_PASSWORD createdb -h localhost -U $DB_USER "$DB_NAME"

# 5. Installation des modules
cd "$ODOO_PATH"
INIT_MODULES=$(IFS=,; echo "${BASE_MODULES[*]}${*:+,}$*")
info "Installation modules: $INIT_MODULES"
python3 odoo-bin \
  --addons-path="$ODOO_PATH/addons,$MODULE_PATH,$MODULE_PATH/../" \
  --database="$DB_NAME" \
  --db_user="$DB_USER" --db_password="$DB_PASSWORD" \
  --http-port="$PORT" \
  --init="$INIT_MODULES" \
  --log-level=info \
  --logfile="$LOG_DIR/odoo_startup_8084.log" \
  --stop-after-init

# 6. Démarrage serveur runtime
info "Démarrage serveur runtime sur $PORT..."
python3 odoo-bin \
  --addons-path="$ODOO_PATH/addons,$MODULE_PATH,$MODULE_PATH/../" \
  --database="$DB_NAME" \
  --db_user="$DB_USER" --db_password="$DB_PASSWORD" \
  --http-port="$PORT" \
  --log-level=info \
  --logfile="$LOG_DIR/odoo_runtime_8084.log" &
PID=$!
echo $PID > "$LOG_DIR/odoo_8084.pid"

# 7. Attendre disponibilité HTTP
for i in {1..40}; do
  if curl -s http://localhost:$PORT >/dev/null 2>&1; then
    info "Serveur prêt: http://localhost:$PORT"
    break
  fi
  echo -n "."; sleep 1
done

echo
info "Base: $DB_NAME | Port: $PORT"
info "Logs: $LOG_DIR/odoo_startup_8084.log et $LOG_DIR/odoo_runtime_8084.log"

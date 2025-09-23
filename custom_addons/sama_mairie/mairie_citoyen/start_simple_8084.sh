#!/bin/bash
# Démarrage Odoo sur 8084 en conservant la base existante
set -e
ODOO_PATH="/var/odoo/odoo18"
VENV_PATH="/home/grand-as/odoo-venv"
MODULE_PATH="/home/grand-as/psagsn/custom_addons/mairie_citoyen"
DB_NAME="mairie_citoyen_test_8084"
DB_USER="odoo"
DB_PASSWORD="odoo"
PORT="8084"
LOG_DIR="$MODULE_PATH/scripts_temp/logs"

RED='\033[0;31m'; GREEN='\033[0;32m'; YELLOW='\033[1;33m'; NC='\033[0m'
log(){ echo -e "$1"; }

mkdir -p "$LOG_DIR"
"$MODULE_PATH/stop_odoo_8084.sh" || true

# Vérifier la base
if ! PGPASSWORD=$DB_PASSWORD psql -h localhost -U $DB_USER -lqt | cut -d '|' -f1 | grep -qw "$DB_NAME"; then
  log "${RED}[ERROR]${NC} Base $DB_NAME inexistante. Lancez ./start_odoo_8084.sh pour la créer."
  exit 1
fi

source "$VENV_PATH/bin/activate"
cd "$ODOO_PATH"

python3 odoo-bin \
  --addons-path="$ODOO_PATH/addons,$MODULE_PATH/../" \
  --database="$DB_NAME" \
  --db_user="$DB_USER" \
  --db_password="$DB_PASSWORD" \
  --http-port="$PORT" \
  --log-level=info \
  --logfile="$LOG_DIR/odoo_runtime.log" \
  --dev=reload,qweb,werkzeug,xml &

PID=$!
echo $PID > "$LOG_DIR/odoo.pid"
log "${GREEN}[INFO]${NC} Odoo démarré (PID $PID) sur http://localhost:$PORT"

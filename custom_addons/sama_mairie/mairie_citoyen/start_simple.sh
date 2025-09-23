#!/bin/bash

# ========================================
# DÉMARRAGE SIMPLE MAIRIE CITOYEN
# ========================================

echo "🚀 Démarrage Mairie Citoyen..."

# Configuration
DB_NAME="mairie_citoyen_test_8084"
PORT="8084"
ADDONS_PATH="/var/odoo/odoo18/addons,/home/grand-as/psagsn/custom_addons"
ODOO_BIN="/var/odoo/odoo18/odoo-bin"
VENV_PATH="/home/grand-as/odoo-venv"

# Arrêt serveur existant
pkill -f "odoo-bin.*$PORT" 2>/dev/null || true
sleep 2

# Activation environnement virtuel
source $VENV_PATH/bin/activate

# Démarrage
python3 $ODOO_BIN \
    --addons-path=$ADDONS_PATH \
    --database=$DB_NAME \
    --db_user=odoo \
    --db_password=odoo \
    --http-port=$PORT \
    --log-level=info \
    --logfile=/home/grand-as/psagsn/custom_addons/mairie_citoyen/scripts_temp/logs/odoo_runtime.log \
    --dev=reload,qweb,werkzeug,xml &

echo "✅ Serveur démarré sur le port $PORT"
echo "🌐 Accès : http://localhost:$PORT/mairie/public"
echo "🔧 Arrêter : pkill -f 'odoo-bin.*$PORT'"
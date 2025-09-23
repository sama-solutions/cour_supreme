#!/bin/bash
# Démarre Odoo avec la configuration locale odoo.conf située dans ce module
# N'arrête ou ne modifie aucun autre service en cours

set -e
MODULE_PATH="/home/grand-as/psagsn/custom_addons/mairie_citoyen"
ODOO_PATH="/var/odoo/odoo18"
VENV_PATH="/home/grand-as/odoo-venv"
CONF="$MODULE_PATH/odoo.conf"
DB_NAME="mairie_citoyen_test_8081"

source "$VENV_PATH/bin/activate"
cd "$ODOO_PATH"
exec python3 odoo-bin --config="$CONF" --database="$DB_NAME"

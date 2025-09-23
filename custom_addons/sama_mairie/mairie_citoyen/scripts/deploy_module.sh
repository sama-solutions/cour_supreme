#!/bin/bash

# Script de déploiement du module mairie_citoyen
# À exécuter depuis le répertoire du module

set -e

# Configuration
ODOO_PATH="/var/odoo/odoo18"
VENV_PATH="/home/grand-as/odoo-venv"
DB_NAME="mairie_production"
DB_USER="odoo"
DB_PASSWORD="odoo"
ODOO_PORT="8088"
MODULE_NAME="mairie_citoyen"

# Répertoire du module (répertoire parent de scripts/)
MODULE_DIR="$(dirname "$(pwd)")"
SCRIPTS_DIR="$(pwd)"

echo "=========================================="
echo "  DÉPLOIEMENT MODULE MAIRIE CITOYEN"
echo "=========================================="
echo "Module: $MODULE_DIR"
echo "Scripts: $SCRIPTS_DIR"
echo "Port: $ODOO_PORT"
echo "=========================================="

# Fonction pour afficher les messages avec timestamp
log() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] $1"
}

# Vérifier qu'on est dans le bon répertoire
if [ ! -f "../__manifest__.py" ]; then
    log "ERREUR: Ce script doit être exécuté depuis le répertoire scripts/ du module"
    log "Usage: cd mairie_citoyen/scripts && ./deploy_module.sh"
    exit 1
fi

# Arrêter les processus existants
log "Arrêt des processus Odoo existants..."
pkill -f "odoo.*8088" || true
fuser -k 8088/tcp 2>/dev/null || true
sleep 3

# Activation de l'environnement virtuel
log "Activation de l'environnement virtuel..."
source "$VENV_PATH/bin/activate"

# Configuration PostgreSQL
export PGPASSWORD="$DB_PASSWORD"

# Vérifier/créer la base de données
log "Vérification de la base de données..."
if ! psql -U $DB_USER -lqt | cut -d \| -f 1 | grep -qw $DB_NAME; then
    log "Création de la base de données..."
    createdb -U $DB_USER $DB_NAME
fi

# Création du répertoire de logs
mkdir -p logs

# Aller dans le répertoire parent du module
cd "$MODULE_DIR/.."

# Définir le chemin des addons
ADDONS_PATH="$ODOO_PATH/addons,$ODOO_PATH/odoo/addons,."

# Fichier de log
LOG_FILE="$MODULE_DIR/scripts/logs/deploy_$(date +%Y%m%d_%H%M%S).log"

log "Installation du module $MODULE_NAME..."

# Installation du module
python "$ODOO_PATH/odoo-bin" \
    --database="$DB_NAME" \
    --addons-path="$ADDONS_PATH" \
    --init="$MODULE_NAME" \
    --stop-after-init \
    --without-demo=all \
    --log-level=info \
    --workers=0 \
    --max-cron-threads=0 \
    --db_user="$DB_USER" \
    --db_password="$DB_PASSWORD" \
    2>&1 | tee "$LOG_FILE"

if [ $? -eq 0 ]; then
    log "✅ Module installé avec succès"
else
    log "⚠️  Problème lors de l'installation, vérification du statut..."
fi

# Vérifier l'installation
MODULE_STATUS=$(psql -U $DB_USER -d $DB_NAME -tAc "SELECT state FROM ir_module_module WHERE name='$MODULE_NAME'" 2>/dev/null)
log "Statut du module: $MODULE_STATUS"

log "Démarrage du serveur..."

# Lancement du serveur en arrière-plan
nohup python "$ODOO_PATH/odoo-bin" \
    --database="$DB_NAME" \
    --addons-path="$ADDONS_PATH" \
    --xmlrpc-port="$ODOO_PORT" \
    --log-level=info \
    --workers=0 \
    --max-cron-threads=0 \
    --without-demo=all \
    --db-filter="^${DB_NAME}$" \
    --db_user="$DB_USER" \
    --db_password="$DB_PASSWORD" \
    > "$MODULE_DIR/scripts/logs/server_$(date +%Y%m%d_%H%M%S).log" 2>&1 &

# Récupérer le PID
ODOO_PID=$!
echo $ODOO_PID > "$MODULE_DIR/scripts/odoo.pid"

log "✅ Serveur démarré en arrière-plan (PID: $ODOO_PID)"

# Attendre que le serveur soit prêt
log "Attente du démarrage du serveur..."
for i in {1..30}; do
    if curl -s -o /dev/null http://localhost:$ODOO_PORT; then
        log "✅ Serveur accessible sur http://localhost:$ODOO_PORT"
        break
    fi
    sleep 2
    echo -n "."
done

echo ""
echo "=========================================="
echo "  DÉPLOIEMENT TERMINÉ"
echo "=========================================="
echo "🌐 URL: http://localhost:$ODOO_PORT"
echo "📊 Base: $DB_NAME"
echo "🔑 Login: admin / admin"
echo "📋 PID: $ODOO_PID"
echo "📄 Logs: $LOG_FILE"
echo ""
echo "🛑 Pour arrêter: ./stop_server.sh"
echo "📊 Pour vérifier: ./check_status.sh"
echo "=========================================="
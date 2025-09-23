#!/bin/bash

# Script pour démarrer Odoo en arrière-plan sur le port 8088

set -e

# Configuration
ODOO_PATH="/var/odoo/odoo18"
VENV_PATH="/home/grand-as/odoo-venv"
DB_NAME="mairie_production"
DB_USER="odoo"
DB_PASSWORD="odoo"
ODOO_PORT="8088"

echo "=========================================="
echo "  DÉMARRAGE ODOO EN ARRIÈRE-PLAN"
echo "=========================================="

# Fonction pour afficher les messages avec timestamp
log() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] $1"
}

# Arrêter tous les processus Odoo existants
log "Arrêt des processus Odoo existants..."
pkill -f "odoo.*8088" || true
fuser -k 8088/tcp 2>/dev/null || true
sleep 3

# Activation de l'environnement virtuel
log "Activation de l'environnement virtuel..."
source "$VENV_PATH/bin/activate"

# Configuration PostgreSQL
export PGPASSWORD="$DB_PASSWORD"

# Création du répertoire de logs
mkdir -p scripts_temp/logs

# Aller dans le répertoire des addons
cd /home/grand-as/psagsn/custom_addons

# Définir le chemin des addons complet
ADDONS_PATH="$ODOO_PATH/addons,$ODOO_PATH/odoo/addons,."

# Fichier de log
LOG_FILE="scripts_temp/logs/odoo_background_$(date +%Y%m%d_%H%M%S).log"

log "Démarrage du serveur Odoo en arrière-plan..."
log "Port: $ODOO_PORT"
log "Base de données: $DB_NAME"
log "Logs: $LOG_FILE"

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
    > "$LOG_FILE" 2>&1 &

# Récupérer le PID
ODOO_PID=$!
echo $ODOO_PID > scripts_temp/odoo.pid

log "✅ Serveur Odoo démarré en arrière-plan"
log "PID: $ODOO_PID"
log "URL: http://localhost:$ODOO_PORT"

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
echo "  SERVEUR ODOO DÉMARRÉ AVEC SUCCÈS"
echo "=========================================="
echo "🌐 URL: http://localhost:$ODOO_PORT"
echo "📊 Base de données: $DB_NAME"
echo "🔑 Login: admin / admin"
echo "📋 PID: $ODOO_PID"
echo "📄 Logs: $LOG_FILE"
echo ""
echo "📦 Pour installer le module mairie_citoyen:"
echo "  1. Ouvrir http://localhost:$ODOO_PORT"
echo "  2. Se connecter avec admin/admin"
echo "  3. Aller dans Apps"
echo "  4. Chercher 'mairie'"
echo "  5. Cliquer sur 'Installer'"
echo ""
echo "🛑 Pour arrêter le serveur:"
echo "  ./scripts_temp/stop_server.sh"
echo "  ou: kill $ODOO_PID"
echo "=========================================="
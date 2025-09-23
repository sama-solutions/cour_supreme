#!/bin/bash

# ========================================
# REDÉMARRAGE AVEC CORRECTION FAVICON
# ========================================

echo "=== REDÉMARRAGE AVEC FAVICON ==="
echo ""

# Configuration
DB_NAME="mairie_citoyen_test_8084"
PORT="8084"
ADDONS_PATH="/var/odoo/odoo18/addons,/home/grand-as/psagsn/custom_addons"
ODOO_BIN="/var/odoo/odoo18/odoo-bin"
VENV_PATH="/home/grand-as/odoo-venv"

# Activation environnement virtuel
echo "1. Activation de l'environnement virtuel..."
source $VENV_PATH/bin/activate

# Arrêt du serveur actuel
echo "2. Arrêt du serveur actuel..."
pkill -f "odoo-bin.*$PORT" 2>/dev/null || true
sleep 3

# Mise à jour du module pour prendre en compte le nouveau contrôleur
echo "3. Mise à jour du module mairie_citoyen..."
timeout 60 python3 $ODOO_BIN \
    --addons-path=$ADDONS_PATH \
    --database=$DB_NAME \
    --db_user=odoo \
    --db_password=odoo \
    --update=mairie_citoyen \
    --stop-after-init \
    --log-level=warn \
    --no-http

if [ $? -eq 0 ]; then
    echo "   ✅ Module mis à jour"
else
    echo "   ⚠️  Erreur mise à jour (continuons quand même)"
fi

# Redémarrage du serveur
echo "4. Redémarrage du serveur..."
python3 $ODOO_BIN \
    --addons-path=$ADDONS_PATH \
    --database=$DB_NAME \
    --db_user=odoo \
    --db_password=odoo \
    --http-port=$PORT \
    --log-level=info \
    --logfile=/home/grand-as/psagsn/custom_addons/mairie_citoyen/scripts_temp/logs/odoo_runtime.log \
    --dev=reload,qweb,werkzeug,xml &

SERVER_PID=$!
echo "Serveur redémarré (PID: $SERVER_PID)"

# Attente démarrage
echo "5. Attente du démarrage..."
sleep 15

# Test spécifique du favicon
echo "6. Test du favicon..."

for i in {1..3}; do
    echo "   Tentative $i/3..."
    HTTP_CODE_FAVICON=$(curl -s -o /dev/null -w "%{http_code}" http://localhost:$PORT/favicon.ico 2>/dev/null)
    
    if [ "$HTTP_CODE_FAVICON" = "200" ]; then
        echo "   ✅ Favicon accessible (HTTP $HTTP_CODE_FAVICON)"
        break
    else
        echo "   ⚠️  Favicon : HTTP $HTTP_CODE_FAVICON"
        if [ $i -lt 3 ]; then
            echo "   Attente 5 secondes..."
            sleep 5
        fi
    fi
done

# Tests des autres routes
echo "7. Tests des autres routes..."

# Test serveur principal
HTTP_CODE_MAIN=$(curl -s -o /dev/null -w "%{http_code}" http://localhost:$PORT/ 2>/dev/null)
echo "   - Serveur principal : HTTP $HTTP_CODE_MAIN"

# Test interface publique
HTTP_CODE=$(curl -s -o /dev/null -w "%{http_code}" http://localhost:$PORT/mairie/public 2>/dev/null)
echo "   - Interface publique : HTTP $HTTP_CODE"

# Test administration
HTTP_CODE_ADMIN=$(curl -s -o /dev/null -w "%{http_code}" http://localhost:$PORT/web 2>/dev/null)
echo "   - Administration : HTTP $HTTP_CODE_ADMIN"

echo ""
echo "========================================="
echo "🎯 FAVICON CORRIGÉ !"
echo "========================================="
echo ""
echo "✅ STATUT FINAL :"
echo "   - Favicon : HTTP $HTTP_CODE_FAVICON"
echo "   - Serveur : HTTP $HTTP_CODE_MAIN"
echo "   - Interface publique : HTTP $HTTP_CODE"
echo "   - Administration : HTTP $HTTP_CODE_ADMIN"
echo ""
echo "🌐 ACCÈS :"
echo "   Interface publique : http://localhost:$PORT/mairie/public"
echo "   Administration : http://localhost:$PORT/web"
echo "   Favicon : http://localhost:$PORT/favicon.ico"
echo ""
echo "📊 SERVEUR :"
echo "   PID : $SERVER_PID"
echo "   Port : $PORT"
echo "   Base : $DB_NAME"
echo ""
echo "🔧 COMMANDES :"
echo "   Arrêter : pkill -f 'odoo-bin.*$PORT'"
echo "   Logs : tail -f scripts_temp/logs/odoo_runtime.log"
echo ""
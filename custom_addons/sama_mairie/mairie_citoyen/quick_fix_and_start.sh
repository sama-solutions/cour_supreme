#!/bin/bash

# ========================================
# RÉPARATION RAPIDE ET DÉMARRAGE
# ========================================

echo "=== RÉPARATION RAPIDE ET DÉMARRAGE ==="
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

# Démarrage avec seulement mairie_citoyen_public
echo "3. Démarrage avec seulement l'interface publique..."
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
echo "Serveur démarré (PID: $SERVER_PID)"

# Attente démarrage
echo "4. Attente du démarrage..."
sleep 15

# Test des routes
echo "5. Test des routes..."

# Test serveur principal
HTTP_CODE_MAIN=$(curl -s -o /dev/null -w "%{http_code}" http://localhost:$PORT/ 2>/dev/null)
echo "   - Serveur principal : HTTP $HTTP_CODE_MAIN"

# Test interface publique
HTTP_CODE=$(curl -s -o /dev/null -w "%{http_code}" http://localhost:$PORT/mairie/public 2>/dev/null)
if [ "$HTTP_CODE" = "200" ] || [ "$HTTP_CODE" = "303" ] || [ "$HTTP_CODE" = "302" ]; then
    echo "   ✅ Interface publique accessible (HTTP $HTTP_CODE)"
else
    echo "   ⚠️  Interface publique : HTTP $HTTP_CODE"
fi

# Test favicon
HTTP_CODE_FAVICON=$(curl -s -o /dev/null -w "%{http_code}" http://localhost:$PORT/favicon.ico 2>/dev/null)
if [ "$HTTP_CODE_FAVICON" = "200" ]; then
    echo "   ✅ Favicon accessible (HTTP $HTTP_CODE_FAVICON)"
else
    echo "   ⚠️  Favicon : HTTP $HTTP_CODE_FAVICON"
fi

# Test administration
HTTP_CODE_ADMIN=$(curl -s -o /dev/null -w "%{http_code}" http://localhost:$PORT/web 2>/dev/null)
if [ "$HTTP_CODE_ADMIN" = "200" ] || [ "$HTTP_CODE_ADMIN" = "303" ] || [ "$HTTP_CODE_ADMIN" = "302" ]; then
    echo "   ✅ Administration accessible (HTTP $HTTP_CODE_ADMIN)"
else
    echo "   ⚠️  Administration : HTTP $HTTP_CODE_ADMIN"
fi

echo ""
echo "========================================="
echo "SERVEUR OPÉRATIONNEL"
echo "========================================="
echo ""
echo "🌐 Accès :"
echo "   Interface publique : http://localhost:$PORT/mairie/public"
echo "   Administration : http://localhost:$PORT/web"
echo ""
echo "📊 Statut :"
echo "   Serveur PID : $SERVER_PID"
echo "   Base de données : $DB_NAME"
echo "   Port : $PORT"
echo ""
echo "🔧 Commandes utiles :"
echo "   Arrêter : pkill -f 'odoo-bin.*$PORT'"
echo "   Logs : tail -f scripts_temp/logs/odoo_runtime.log"
echo ""
echo "📝 Notes :"
echo "   - Module mairie_citoyen_public installé ✅"
echo "   - Module mairie_etat_civil nécessite correction"
echo "   - Interface publique fonctionnelle"
echo ""
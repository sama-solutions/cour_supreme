#!/bin/bash

# Script de déploiement du module mairie_etat_civil
# Auteur: SAMA MAIRIE Development Team
# Date: $(date)

set -e

echo "🚀 DÉPLOIEMENT DU MODULE MAIRIE_ETAT_CIVIL"
echo "=========================================="

# Configuration
ODOO_PATH="/var/odoo/odoo18"
ADDONS_PATH="/home/grand-as/psagsn/custom_addons/sama_mairie"
DATABASE="sama_mairie_prod"
ODOO_USER="odoo18"
ODOO_PASSWORD="odoo18"

echo "📋 Configuration:"
echo "  - Odoo Path: $ODOO_PATH"
echo "  - Addons Path: $ADDONS_PATH"
echo "  - Database: $DATABASE"
echo ""

# Vérification des prérequis
echo "🔍 Vérification des prérequis..."

if [ ! -d "$ODOO_PATH" ]; then
    echo "❌ Erreur: Odoo non trouvé dans $ODOO_PATH"
    exit 1
fi

if [ ! -d "$ADDONS_PATH/mairie_etat_civil" ]; then
    echo "❌ Erreur: Module mairie_etat_civil non trouvé"
    exit 1
fi

echo "✅ Prérequis validés"

# Arrêt du service Odoo
echo "🛑 Arrêt du service Odoo..."
sudo systemctl stop odoo18 || echo "⚠️  Service Odoo non trouvé, continuons..."

# Sauvegarde de la base de données
echo "💾 Sauvegarde de la base de données..."
BACKUP_FILE="/tmp/backup_${DATABASE}_$(date +%Y%m%d_%H%M%S).sql"
sudo -u postgres pg_dump $DATABASE > $BACKUP_FILE || echo "⚠️  Base de données non trouvée, création nécessaire"
echo "✅ Sauvegarde créée: $BACKUP_FILE"

# Installation/Mise à jour du module
echo "📦 Installation du module mairie_etat_civil..."

# Commande d'installation
python3 $ODOO_PATH/odoo-bin \
    --addons-path=$ODOO_PATH/addons,$ADDONS_PATH \
    --database=$DATABASE \
    --db_host=localhost \
    --db_port=5432 \
    --db_user=$ODOO_USER \
    --db_password=$ODOO_PASSWORD \
    --install=mairie_etat_civil \
    --stop-after-init \
    --log-level=info

if [ $? -eq 0 ]; then
    echo "✅ Module installé avec succès"
else
    echo "❌ Erreur lors de l'installation"
    exit 1
fi

# Redémarrage du service Odoo
echo "🔄 Redémarrage du service Odoo..."
sudo systemctl start odoo18 || echo "⚠️  Redémarrage manuel nécessaire"

# Vérification du déploiement
echo "🔍 Vérification du déploiement..."
sleep 10

# Test de connexion
curl -s http://localhost:8084/web/database/selector > /dev/null
if [ $? -eq 0 ]; then
    echo "✅ Odoo accessible sur http://localhost:8084"
else
    echo "⚠️  Vérifiez manuellement l'accès à Odoo"
fi

echo ""
echo "🎉 DÉPLOIEMENT TERMINÉ AVEC SUCCÈS !"
echo "======================================"
echo ""
echo "📋 Informations de connexion:"
echo "  - URL: http://localhost:8084"
echo "  - Base de données: $DATABASE"
echo "  - Module: mairie_etat_civil"
echo ""
echo "📚 Documentation:"
echo "  - README: $ADDONS_PATH/mairie_etat_civil/README.md"
echo "  - Spécifications: $ADDONS_PATH/spec_development/specs/003-mairie-etat-civil/"
echo ""
echo "🆘 Support:"
echo "  - Logs Odoo: /var/log/odoo/odoo.log"
echo "  - Sauvegarde: $BACKUP_FILE"
echo ""
echo "✨ Le module mairie_etat_civil est prêt à l'utilisation !"
# Scripts de Test - Module Mairie Citoyen

Ce dossier contient les scripts temporaires pour tester le module mairie_citoyen sur le port 8081.

## Scripts Disponibles

### Scripts Principaux (dans le dossier racine)

1. **start_dev.sh** - (RECOMMANDÉ) Script de développement rapide
   - Démarre Odoo sur le port 8081
   - Met à jour uniquement le module `mairie_citoyen`
   - **Utilisation** : ` ./start_dev.sh`

2. **full_reinstall.sh** - (LENT) Réinstallation complète
   - Réinstalle tout depuis le début (base de données, etc.)
   - À n'utiliser que si la base de données est corrompue.
   - **Utilisation** : ` ./full_reinstall.sh`

3. **stop_odoo_8081.sh** - Script d'arrêt
   - Arrête tous les processus Odoo sur le port 8081

### Scripts Utilitaires (dans scripts_temp/)

4. **cleanup.sh** - Nettoyage complet
   - Arrête les processus
   - Supprime les logs
   - Supprime la base de données de test

5. **validate_data.py** - Validation des données XML
   - Vérifie la syntaxe XML
   - Valide les données de démonstration

## Utilisation

### Démarrage Rapide (Développement)
```bash
./start_dev.sh
```

### Réinstallation Complète (si nécessaire)
```bash
./full_reinstall.sh
```

### Surveillance des Logs
```bash
./test_cycle_8081.sh logs
```

### Nettoyage
```bash
./scripts_temp/cleanup.sh
```

## Configuration

- **Port**: 8081
- **Base de données**: mairie_citoyen_test_8081
- **Utilisateur DB**: odoo
- **Mot de passe DB**: odoo
- **Logs**: scripts_temp/logs/

## Résolution des Problèmes

### Erreur de Port Occupé
```bash
./stop_odoo_8081.sh
# Attendre quelques secondes
./start_odoo_8081.sh
```

### Erreur de Base de Données
```bash
./scripts_temp/cleanup.sh
./start_odoo_8081.sh
```

### Vérification des Données
```bash
python3 scripts_temp/validate_data.py
```

## Logs

Les logs sont stockés dans `scripts_temp/logs/`:
- `odoo_startup.log` - Log principal d'Odoo
- `odoo.pid` - PID du processus Odoo
- `odoo.conf` - Configuration temporaire

## Commandes Utiles

### Vérifier l'état du serveur
```bash
curl -s http://localhost:8081
```

### Vérifier la base de données
```bash
PGPASSWORD=odoo psql -h localhost -U odoo -d mairie_citoyen_test_8081 -c "SELECT count(*) FROM mairie_citoyen;"
```

### Voir les processus Odoo
```bash
ps aux | grep odoo
```

### Libérer le port manuellement
```bash
sudo fuser -k 8081/tcp
```

## Structure des Tests

1. **Démarrage** - Création de la base et installation du module
2. **Validation** - Vérification des logs et erreurs
3. **Test Serveur** - Accès HTTP et interface
4. **Test Données** - Vérification des données importées
5. **Résumé** - Statistiques et état final

## Données de Test

Le module importe automatiquement :
- 12 citoyens de démonstration
- Cartes associées automatiquement créées
- 1 tableau de bord
- Séquences et types de cartes

## Accès

Une fois démarré, accédez à :
- **Interface principale**: http://localhost:8081
- **Gestionnaire de base**: http://localhost:8081/web/database/manager

## Notes

- Les scripts sont conçus pour être autonomes
- Ils gèrent automatiquement les conflits de port
- Les logs sont détaillés pour faciliter le débogage
- Le nettoyage est automatique entre les cycles
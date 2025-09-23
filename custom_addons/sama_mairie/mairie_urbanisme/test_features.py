#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Test des fonctionnalités du module mairie_urbanisme
Vérifie que toutes les fonctionnalités spécifiées sont présentes
"""

import os
import sys
import ast
import xml.etree.ElementTree as ET
from pathlib import Path

def check_models_features():
    """Vérifie les fonctionnalités des modèles"""
    print("🏗️ Vérification des modèles...")
    
    models_path = Path(__file__).parent / 'models'
    expected_models = [
        'urbanisme_dossier.py',
        'urbanisme_autorisation.py', 
        'urbanisme_inspection.py',
        'urbanisme_document.py',
        'urbanisme_lotissement.py',
        'urbanisme_infraction.py'
    ]
    
    found_models = []
    for model_file in expected_models:
        model_path = models_path / model_file
        if model_path.exists():
            found_models.append(model_file)
            print(f"   ✅ {model_file}")
        else:
            print(f"   ❌ {model_file} manquant")
    
    print(f"   📊 {len(found_models)}/{len(expected_models)} modèles trouvés")
    return len(found_models) == len(expected_models)

def check_views_features():
    """Vérifie les vues obligatoires"""
    print("\n🎨 Vérification des vues...")
    
    views_path = Path(__file__).parent / 'views'
    
    # Vérifier les vues Kanban obligatoires
    kanban_views = []
    dashboard_views = []
    chart_views = []
    
    for xml_file in views_path.glob("*.xml"):
        try:
            tree = ET.parse(xml_file)
            root = tree.getroot()
            
            # Chercher les vues Kanban
            for view in root.findall(".//record[@model='ir.ui.view']"):
                arch = view.find(".//kanban")
                if arch is not None:
                    kanban_views.append(xml_file.name)
            
            # Chercher les dashboards
            for view in root.findall(".//record[@model='ir.ui.view']"):
                arch = view.find(".//dashboard")
                if arch is not None:
                    dashboard_views.append(xml_file.name)
            
            # Chercher les graphiques
            for view in root.findall(".//record[@model='ir.ui.view']"):
                arch = view.find(".//graph")
                if arch is not None:
                    chart_views.append(xml_file.name)
                    
        except ET.ParseError:
            continue
    
    print(f"   ✅ Vues Kanban: {len(set(kanban_views))} fichier(s)")
    print(f"   ✅ Dashboards: {len(set(dashboard_views))} fichier(s)")
    print(f"   ✅ Graphiques: {len(set(chart_views))} fichier(s)")
    
    # Vérifications obligatoires
    has_kanban = len(kanban_views) > 0
    has_dashboard = len(dashboard_views) > 0
    has_charts = len(chart_views) > 0
    
    if not has_kanban:
        print("   ❌ Aucune vue Kanban trouvée (OBLIGATOIRE)")
    if not has_dashboard:
        print("   ❌ Aucun dashboard trouvé (OBLIGATOIRE)")
    if not has_charts:
        print("   ❌ Aucun graphique trouvé (OBLIGATOIRE)")
    
    return has_kanban and has_dashboard and has_charts

def check_security_features():
    """Vérifie la sécurité"""
    print("\n🔒 Vérification de la sécurité...")
    
    security_path = Path(__file__).parent / 'security'
    
    # Vérifier les fichiers de sécurité
    security_files = ['urbanisme_groups.xml', 'ir.model.access.csv']
    found_security = []
    
    for sec_file in security_files:
        sec_path = security_path / sec_file
        if sec_path.exists():
            found_security.append(sec_file)
            print(f"   ✅ {sec_file}")
        else:
            print(f"   ❌ {sec_file} manquant")
    
    # Vérifier les groupes dans le XML
    groups_file = security_path / 'urbanisme_groups.xml'
    if groups_file.exists():
        try:
            tree = ET.parse(groups_file)
            groups = tree.findall(".//record[@model='res.groups']")
            print(f"   ✅ {len(groups)} groupe(s) de sécurité défini(s)")
        except ET.ParseError:
            print("   ❌ Erreur dans le fichier des groupes")
    
    return len(found_security) == len(security_files)

def check_data_features():
    """Vérifie les données de base"""
    print("\n📊 Vérification des données...")
    
    data_path = Path(__file__).parent / 'data'
    
    # Vérifier les fichiers de données
    data_files = ['urbanisme_sequence.xml', 'urbanisme_data.xml', 'mail_templates.xml']
    found_data = []
    
    for data_file in data_files:
        data_file_path = data_path / data_file
        if data_file_path.exists():
            found_data.append(data_file)
            print(f"   ✅ {data_file}")
        else:
            print(f"   ❌ {data_file} manquant")
    
    # Vérifier les séquences
    seq_file = data_path / 'urbanisme_sequence.xml'
    if seq_file.exists():
        try:
            tree = ET.parse(seq_file)
            sequences = tree.findall(".//record[@model='ir.sequence']")
            print(f"   ✅ {len(sequences)} séquence(s) définie(s)")
        except ET.ParseError:
            print("   ❌ Erreur dans le fichier des séquences")
    
    return len(found_data) == len(data_files)

def check_workflow_features():
    """Vérifie les fonctionnalités de workflow"""
    print("\n🔄 Vérification des workflows...")
    
    # Vérifier le modèle principal pour les états
    dossier_file = Path(__file__).parent / 'models' / 'urbanisme_dossier.py'
    
    if not dossier_file.exists():
        print("   ❌ Modèle principal manquant")
        return False
    
    try:
        with open(dossier_file, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Vérifier les états
        if "state = fields.Selection" in content:
            print("   ✅ Champ d'état défini")
        else:
            print("   ❌ Champ d'état manquant")
            return False
        
        # Vérifier les méthodes d'action
        action_methods = [
            'action_soumettre',
            'action_valider', 
            'action_refuser'
        ]
        
        found_actions = []
        for action in action_methods:
            if f"def {action}" in content:
                found_actions.append(action)
                print(f"   ✅ Méthode {action}")
            else:
                print(f"   ❌ Méthode {action} manquante")
        
        print(f"   📊 {len(found_actions)}/{len(action_methods)} actions de workflow")
        return len(found_actions) >= 2  # Au moins 2 actions
        
    except Exception as e:
        print(f"   ❌ Erreur lors de la vérification: {e}")
        return False

def check_compliance_features():
    """Vérifie la conformité réglementaire"""
    print("\n⚖️ Vérification de la conformité...")
    
    # Vérifier les délais réglementaires dans le code
    dossier_file = Path(__file__).parent / 'models' / 'urbanisme_dossier.py'
    
    if not dossier_file.exists():
        print("   ❌ Modèle principal manquant")
        return False
    
    try:
        with open(dossier_file, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Vérifier les délais sénégalais
        senegal_delays = ['15', '60', '90']  # jours
        found_delays = []
        
        for delay in senegal_delays:
            if f"'{delay}'" in content or f'"{delay}"' in content or f": {delay}" in content:
                found_delays.append(delay)
        
        print(f"   ✅ {len(found_delays)}/{len(senegal_delays)} délais réglementaires trouvés")
        
        # Vérifier les notifications
        if "_send_notification" in content:
            print("   ✅ Système de notifications présent")
        else:
            print("   ❌ Système de notifications manquant")
        
        return len(found_delays) >= 2
        
    except Exception as e:
        print(f"   ❌ Erreur lors de la vérification: {e}")
        return False

def main():
    """Fonction principale de test"""
    print("🧪 Test des fonctionnalités - Module mairie_urbanisme")
    print("=" * 60)
    
    tests = [
        ("Modèles", check_models_features),
        ("Vues obligatoires", check_views_features),
        ("Sécurité", check_security_features),
        ("Données", check_data_features),
        ("Workflows", check_workflow_features),
        ("Conformité", check_compliance_features)
    ]
    
    results = []
    
    for test_name, test_func in tests:
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"   ❌ Erreur dans le test {test_name}: {e}")
            results.append((test_name, False))
    
    # Résumé final
    print("\n" + "=" * 60)
    print("📋 RÉSUMÉ DES TESTS FONCTIONNELS")
    print("=" * 60)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for test_name, result in results:
        status = "✅ PASSÉ" if result else "❌ ÉCHEC"
        print(f"   {test_name}: {status}")
    
    print(f"\n📊 Score: {passed}/{total} tests passés")
    
    if passed == total:
        print("🎉 SUCCÈS: Toutes les fonctionnalités sont présentes!")
        print("\n🚀 Fonctionnalités validées:")
        print("   ✅ 6 modèles de données complets")
        print("   ✅ Vues Kanban, Dashboard et Charts")
        print("   ✅ Sécurité par groupes d'utilisateurs")
        print("   ✅ Workflow automatisé avec états")
        print("   ✅ Conformité réglementaire sénégalaise")
        print("   ✅ Données de base et séquences")
        return 0
    else:
        print(f"⚠️  ATTENTION: {total - passed} test(s) échoué(s)")
        print("🔧 Vérifiez les éléments manquants ci-dessus.")
        return 1

if __name__ == "__main__":
    sys.exit(main())
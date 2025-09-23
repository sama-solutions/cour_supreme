#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Script de validation des données XML pour le module mairie_citoyen
"""

import xml.etree.ElementTree as ET
import os
import sys

def validate_xml_file(file_path):
    """Valide un fichier XML"""
    print(f"Validation de {file_path}...")
    
    try:
        tree = ET.parse(file_path)
        root = tree.getroot()
        print(f"  ✓ XML valide - Racine: {root.tag}")
        
        # Compter les enregistrements
        records = root.findall('.//record')
        print(f"  ✓ {len(records)} enregistrements trouvés")
        
        # Vérifier les modèles référencés
        models = set()
        for record in records:
            model = record.get('model')
            if model:
                models.add(model)
        
        print(f"  ✓ Modèles référencés: {', '.join(sorted(models))}")
        
        return True
        
    except ET.ParseError as e:
        print(f"  ✗ Erreur XML: {e}")
        return False
    except Exception as e:
        print(f"  ✗ Erreur: {e}")
        return False

def validate_demo_data():
    """Valide spécifiquement les données de démonstration"""
    demo_file = "data/demo_data.xml"
    
    if not os.path.exists(demo_file):
        print(f"✗ Fichier {demo_file} non trouvé")
        return False
    
    try:
        tree = ET.parse(demo_file)
        root = tree.getroot()
        
        # Vérifier les citoyens
        citoyens = root.findall('.//record[@model="mairie.citoyen"]')
        print(f"  ✓ {len(citoyens)} citoyens de démonstration")
        
        # Vérifier les champs obligatoires
        required_fields = ['name', 'cin', 'date_naissance', 'lieu_naissance', 'adresse']
        
        for i, citoyen in enumerate(citoyens, 1):
            citoyen_id = citoyen.get('id', f'citoyen_{i}')
            print(f"    Validation {citoyen_id}...")
            
            fields_found = set()
            for field in citoyen.findall('field'):
                field_name = field.get('name')
                if field_name:
                    fields_found.add(field_name)
            
            missing_fields = set(required_fields) - fields_found
            if missing_fields:
                print(f"      ✗ Champs manquants: {', '.join(missing_fields)}")
                return False
            else:
                print(f"      ✓ Tous les champs obligatoires présents")
        
        return True
        
    except Exception as e:
        print(f"  ✗ Erreur lors de la validation: {e}")
        return False

def main():
    """Fonction principale"""
    print("=== Validation des données XML ===\n")
    
    # Fichiers à valider
    xml_files = [
        "data/demo_data.xml",
        "data/carte_types_data.xml", 
        "data/dashboard_data.xml",
        "views/dashboard_views.xml",
        "views/mairie_citoyen_views.xml",
        "views/mairie_carte_views.xml",
        "views/menu_views.xml",
        "report/carte_citoyen_report.xml"
    ]
    
    all_valid = True
    
    for xml_file in xml_files:
        if os.path.exists(xml_file):
            if not validate_xml_file(xml_file):
                all_valid = False
        else:
            print(f"✗ Fichier {xml_file} non trouvé")
            all_valid = False
        print()
    
    # Validation spéciale pour les données de démonstration
    print("=== Validation spécifique des données de démonstration ===")
    if not validate_demo_data():
        all_valid = False
    
    print("\n=== Résultat ===")
    if all_valid:
        print("✓ Toutes les validations ont réussi")
        return 0
    else:
        print("✗ Certaines validations ont échoué")
        return 1

if __name__ == "__main__":
    sys.exit(main())
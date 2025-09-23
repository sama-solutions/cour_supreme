#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Script de validation du module mairie_urbanisme
Vérifie la structure et la syntaxe sans installer Odoo
"""

import os
import sys
import ast
import xml.etree.ElementTree as ET
from pathlib import Path

def validate_python_syntax(file_path):
    """Valide la syntaxe Python d'un fichier"""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        ast.parse(content)
        return True, None
    except SyntaxError as e:
        return False, f"Erreur de syntaxe: {e}"
    except Exception as e:
        return False, f"Erreur: {e}"

def validate_xml_syntax(file_path):
    """Valide la syntaxe XML d'un fichier"""
    try:
        ET.parse(file_path)
        return True, None
    except ET.ParseError as e:
        return False, f"Erreur XML: {e}"
    except Exception as e:
        return False, f"Erreur: {e}"

def validate_manifest(module_path):
    """Valide le fichier manifest"""
    manifest_path = module_path / '__manifest__.py'
    if not manifest_path.exists():
        return False, "Fichier __manifest__.py manquant"
    
    try:
        with open(manifest_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Vérifier que c'est un dictionnaire valide
        manifest_dict = ast.literal_eval(content)
        
        # Vérifier les champs obligatoires
        required_fields = ['name', 'version', 'depends', 'data']
        missing_fields = [field for field in required_fields if field not in manifest_dict]
        
        if missing_fields:
            return False, f"Champs manquants: {missing_fields}"
        
        return True, manifest_dict
    except Exception as e:
        return False, f"Erreur dans le manifest: {e}"

def main():
    """Fonction principale de validation"""
    print("🧪 Validation du module mairie_urbanisme")
    print("=" * 50)
    
    # Chemin du module
    module_path = Path(__file__).parent
    print(f"📁 Module: {module_path}")
    
    errors = []
    warnings = []
    
    # 1. Validation du manifest
    print("\n1️⃣ Validation du manifest...")
    valid, result = validate_manifest(module_path)
    if valid:
        print("✅ Manifest valide")
        manifest = result
        print(f"   - Nom: {manifest.get('name')}")
        print(f"   - Version: {manifest.get('version')}")
        print(f"   - Dépendances: {manifest.get('depends')}")
    else:
        print(f"❌ Manifest invalide: {result}")
        errors.append(f"Manifest: {result}")
    
    # 2. Validation des fichiers Python
    print("\n2️⃣ Validation des fichiers Python...")
    python_files = list(module_path.rglob("*.py"))
    python_valid = 0
    
    for py_file in python_files:
        if py_file.name == 'validate_module.py':
            continue  # Ignorer ce script
        
        valid, error = validate_python_syntax(py_file)
        if valid:
            print(f"✅ {py_file.relative_to(module_path)}")
            python_valid += 1
        else:
            print(f"❌ {py_file.relative_to(module_path)}: {error}")
            errors.append(f"Python {py_file.name}: {error}")
    
    print(f"   📊 {python_valid}/{len(python_files)-1} fichiers Python valides")
    
    # 3. Validation des fichiers XML
    print("\n3️⃣ Validation des fichiers XML...")
    xml_files = list(module_path.rglob("*.xml"))
    xml_valid = 0
    
    for xml_file in xml_files:
        valid, error = validate_xml_syntax(xml_file)
        if valid:
            print(f"✅ {xml_file.relative_to(module_path)}")
            xml_valid += 1
        else:
            print(f"❌ {xml_file.relative_to(module_path)}: {error}")
            errors.append(f"XML {xml_file.name}: {error}")
    
    print(f"   📊 {xml_valid}/{len(xml_files)} fichiers XML valides")
    
    # 4. Validation de la structure
    print("\n4️⃣ Validation de la structure...")
    required_dirs = ['models', 'views', 'security', 'data']
    required_files = ['__init__.py', '__manifest__.py']
    
    for req_dir in required_dirs:
        dir_path = module_path / req_dir
        if dir_path.exists():
            print(f"✅ Répertoire {req_dir}/")
        else:
            print(f"⚠️  Répertoire {req_dir}/ manquant")
            warnings.append(f"Répertoire {req_dir} manquant")
    
    for req_file in required_files:
        file_path = module_path / req_file
        if file_path.exists():
            print(f"✅ Fichier {req_file}")
        else:
            print(f"❌ Fichier {req_file} manquant")
            errors.append(f"Fichier {req_file} manquant")
    
    # 5. Validation des dépendances dans le manifest
    print("\n5️⃣ Validation des dépendances...")
    if valid and manifest:
        depends = manifest.get('depends', [])
        print(f"   Dépendances déclarées: {depends}")
        
        # Vérifier les dépendances obligatoires
        required_deps = ['base', 'mail']
        missing_deps = [dep for dep in required_deps if dep not in depends]
        if missing_deps:
            print(f"⚠️  Dépendances recommandées manquantes: {missing_deps}")
            warnings.append(f"Dépendances manquantes: {missing_deps}")
        else:
            print("✅ Dépendances de base présentes")
        
        # Vérifier les dépendances interdites
        forbidden_deps = ['account', 'social_media']
        forbidden_found = [dep for dep in forbidden_deps if dep in depends]
        if forbidden_found:
            print(f"❌ Dépendances interdites trouvées: {forbidden_found}")
            errors.append(f"Dépendances interdites: {forbidden_found}")
        else:
            print("✅ Aucune dépendance interdite")
    
    # 6. Résumé final
    print("\n" + "=" * 50)
    print("📋 RÉSUMÉ DE LA VALIDATION")
    print("=" * 50)
    
    if not errors:
        print("🎉 SUCCÈS: Module valide!")
        print(f"   ✅ {python_valid} fichiers Python")
        print(f"   ✅ {xml_valid} fichiers XML")
        print(f"   ✅ Structure correcte")
        
        if warnings:
            print(f"\n⚠️  {len(warnings)} avertissement(s):")
            for warning in warnings:
                print(f"   - {warning}")
        
        print("\n🚀 Le module est prêt pour l'installation!")
        return 0
    else:
        print(f"❌ ÉCHEC: {len(errors)} erreur(s) trouvée(s)")
        for error in errors:
            print(f"   - {error}")
        
        if warnings:
            print(f"\n⚠️  {len(warnings)} avertissement(s):")
            for warning in warnings:
                print(f"   - {warning}")
        
        print("\n🔧 Corrigez les erreurs avant l'installation.")
        return 1

if __name__ == "__main__":
    sys.exit(main())
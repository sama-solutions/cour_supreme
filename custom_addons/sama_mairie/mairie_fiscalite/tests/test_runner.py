#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Script de test automatique pour le module mairie_fiscalite
Exécute tous les tests et génère un rapport de validation
"""

import os
import sys
import subprocess
import json
from datetime import datetime


class FiscaliteTestRunner:
    """Runner de tests pour le module fiscalité"""
    
    def __init__(self):
        self.results = {
            'timestamp': datetime.now().isoformat(),
            'module': 'mairie_fiscalite',
            'tests': {},
            'summary': {
                'total': 0,
                'passed': 0,
                'failed': 0,
                'errors': 0,
                'success_rate': 0.0
            }
        }
    
    def run_syntax_check(self):
        """Vérification de la syntaxe Python"""
        print("🔍 Vérification de la syntaxe Python...")
        
        python_files = []
        for root, dirs, files in os.walk('.'):
            for file in files:
                if file.endswith('.py'):
                    python_files.append(os.path.join(root, file))
        
        syntax_errors = []
        for file_path in python_files:
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    compile(f.read(), file_path, 'exec')
                print(f"  ✅ {file_path}")
            except SyntaxError as e:
                syntax_errors.append(f"{file_path}: {e}")
                print(f"  ❌ {file_path}: {e}")
        
        self.results['tests']['syntax_check'] = {
            'status': 'PASSED' if not syntax_errors else 'FAILED',
            'files_checked': len(python_files),
            'errors': syntax_errors
        }
        
        return len(syntax_errors) == 0
    
    def run_xml_validation(self):
        """Validation des fichiers XML"""
        print("🔍 Validation des fichiers XML...")
        
        xml_files = []
        for root, dirs, files in os.walk('.'):
            for file in files:
                if file.endswith('.xml'):
                    xml_files.append(os.path.join(root, file))
        
        xml_errors = []
        for file_path in xml_files:
            try:
                import xml.etree.ElementTree as ET
                ET.parse(file_path)
                print(f"  ✅ {file_path}")
            except ET.ParseError as e:
                xml_errors.append(f"{file_path}: {e}")
                print(f"  ❌ {file_path}: {e}")
        
        self.results['tests']['xml_validation'] = {
            'status': 'PASSED' if not xml_errors else 'FAILED',
            'files_checked': len(xml_files),
            'errors': xml_errors
        }
        
        return len(xml_errors) == 0
    
    def check_manifest(self):
        """Vérification du manifeste"""
        print("🔍 Vérification du manifeste...")
        
        manifest_path = '__manifest__.py'
        if not os.path.exists(manifest_path):
            self.results['tests']['manifest_check'] = {
                'status': 'FAILED',
                'error': 'Fichier __manifest__.py non trouvé'
            }
            return False
        
        try:
            with open(manifest_path, 'r', encoding='utf-8') as f:
                manifest_content = f.read()
            
            # Vérifications de base
            required_keys = ['name', 'version', 'depends', 'data']
            missing_keys = []
            
            for key in required_keys:
                if f"'{key}'" not in manifest_content and f'"{key}"' not in manifest_content:
                    missing_keys.append(key)
            
            if missing_keys:
                self.results['tests']['manifest_check'] = {
                    'status': 'FAILED',
                    'missing_keys': missing_keys
                }
                print(f"  ❌ Clés manquantes: {missing_keys}")
                return False
            
            print("  ✅ Manifeste valide")
            self.results['tests']['manifest_check'] = {
                'status': 'PASSED'
            }
            return True
            
        except Exception as e:
            self.results['tests']['manifest_check'] = {
                'status': 'FAILED',
                'error': str(e)
            }
            print(f"  ❌ Erreur: {e}")
            return False
    
    def check_file_structure(self):
        """Vérification de la structure des fichiers"""
        print("🔍 Vérification de la structure des fichiers...")
        
        required_structure = {
            'models': ['__init__.py'],
            'views': [],
            'data': [],
            'security': ['ir.model.access.csv'],
            'static/description': ['index.html'],
            'tests': ['__init__.py']
        }
        
        missing_items = []
        
        for directory, required_files in required_structure.items():
            if not os.path.exists(directory):
                missing_items.append(f"Répertoire: {directory}")
                continue
            
            for required_file in required_files:
                file_path = os.path.join(directory, required_file)
                if not os.path.exists(file_path):
                    missing_items.append(f"Fichier: {file_path}")
        
        # Vérifier les fichiers racine
        root_files = ['__init__.py', '__manifest__.py', 'README.md']
        for file in root_files:
            if not os.path.exists(file):
                missing_items.append(f"Fichier racine: {file}")
        
        if missing_items:
            self.results['tests']['file_structure'] = {
                'status': 'FAILED',
                'missing_items': missing_items
            }
            print(f"  ❌ Éléments manquants: {missing_items}")
            return False
        
        print("  ✅ Structure des fichiers correcte")
        self.results['tests']['file_structure'] = {
            'status': 'PASSED'
        }
        return True
    
    def check_dependencies(self):
        """Vérification des dépendances"""
        print("🔍 Vérification des dépendances...")
        
        try:
            # Vérifier que les modules dépendants existent
            expected_deps = ['mairie_citoyen', 'mairie_urbanisme']
            missing_deps = []
            
            for dep in expected_deps:
                dep_path = f"../{dep}"
                if not os.path.exists(dep_path):
                    missing_deps.append(dep)
            
            if missing_deps:
                self.results['tests']['dependencies'] = {
                    'status': 'WARNING',
                    'missing_dependencies': missing_deps,
                    'note': 'Modules dépendants non trouvés dans le répertoire parent'
                }
                print(f"  ⚠️ Dépendances manquantes: {missing_deps}")
                return True  # Warning, pas d'échec
            
            print("  ✅ Toutes les dépendances sont présentes")
            self.results['tests']['dependencies'] = {
                'status': 'PASSED'
            }
            return True
            
        except Exception as e:
            self.results['tests']['dependencies'] = {
                'status': 'FAILED',
                'error': str(e)
            }
            return False
    
    def check_data_files(self):
        """Vérification des fichiers de données"""
        print("🔍 Vérification des fichiers de données...")
        
        required_data_files = [
            'data/fiscalite_sequence.xml',
            'data/fiscalite_types_taxes.xml',
            'data/fiscalite_baremes.xml',
            'data/fiscalite_data.xml',
            'data/mail_templates.xml'
        ]
        
        missing_files = []
        for file_path in required_data_files:
            if not os.path.exists(file_path):
                missing_files.append(file_path)
        
        if missing_files:
            self.results['tests']['data_files'] = {
                'status': 'FAILED',
                'missing_files': missing_files
            }
            print(f"  ❌ Fichiers de données manquants: {missing_files}")
            return False
        
        print("  ✅ Tous les fichiers de données sont présents")
        self.results['tests']['data_files'] = {
            'status': 'PASSED'
        }
        return True
    
    def check_views(self):
        """Vérification des vues obligatoires"""
        print("🔍 Vérification des vues obligatoires...")
        
        required_views = [
            'views/fiscalite_menus.xml',
            'views/fiscalite_dashboard.xml',
            'views/fiscalite_contribuable_views.xml',
            'views/fiscalite_avis_imposition_views.xml',
            'views/fiscalite_paiement_views.xml'
        ]
        
        missing_views = []
        kanban_views = 0
        dashboard_views = 0
        chart_views = 0
        
        for view_file in required_views:
            if not os.path.exists(view_file):
                missing_views.append(view_file)
                continue
            
            # Analyser le contenu pour vérifier les vues obligatoires
            try:
                with open(view_file, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                if 'kanban' in content:
                    kanban_views += content.count('<kanban')
                if 'dashboard' in content:
                    dashboard_views += content.count('<dashboard')
                if 'graph' in content:
                    chart_views += content.count('<graph')
                    
            except Exception as e:
                print(f"  ⚠️ Erreur lors de l'analyse de {view_file}: {e}")
        
        issues = []
        if missing_views:
            issues.append(f"Vues manquantes: {missing_views}")
        if kanban_views < 3:
            issues.append(f"Vues Kanban insuffisantes: {kanban_views}/3 minimum")
        if dashboard_views < 1:
            issues.append(f"Dashboard manquant: {dashboard_views}/1 minimum")
        if chart_views < 3:
            issues.append(f"Graphiques insuffisants: {chart_views}/3 minimum")
        
        if issues:
            self.results['tests']['views_check'] = {
                'status': 'FAILED',
                'issues': issues,
                'kanban_views': kanban_views,
                'dashboard_views': dashboard_views,
                'chart_views': chart_views
            }
            print(f"  ❌ Problèmes détectés: {issues}")
            return False
        
        print(f"  ✅ Vues obligatoires présentes: {kanban_views} Kanban, {dashboard_views} Dashboard, {chart_views} Charts")
        self.results['tests']['views_check'] = {
            'status': 'PASSED',
            'kanban_views': kanban_views,
            'dashboard_views': dashboard_views,
            'chart_views': chart_views
        }
        return True
    
    def run_all_tests(self):
        """Exécute tous les tests"""
        print("🚀 Démarrage des tests du module mairie_fiscalite")
        print("=" * 60)
        
        tests = [
            ('Syntaxe Python', self.run_syntax_check),
            ('Validation XML', self.run_xml_validation),
            ('Manifeste', self.check_manifest),
            ('Structure fichiers', self.check_file_structure),
            ('Dépendances', self.check_dependencies),
            ('Fichiers de données', self.check_data_files),
            ('Vues obligatoires', self.check_views),
        ]
        
        passed = 0
        total = len(tests)
        
        for test_name, test_func in tests:
            print(f"\n📋 Test: {test_name}")
            try:
                if test_func():
                    passed += 1
                    print(f"✅ {test_name}: RÉUSSI")
                else:
                    print(f"❌ {test_name}: ÉCHEC")
            except Exception as e:
                print(f"💥 {test_name}: ERREUR - {e}")
                self.results['tests'][test_name.lower().replace(' ', '_')] = {
                    'status': 'ERROR',
                    'error': str(e)
                }
        
        # Calculer le résumé
        self.results['summary']['total'] = total
        self.results['summary']['passed'] = passed
        self.results['summary']['failed'] = total - passed
        self.results['summary']['success_rate'] = (passed / total) * 100
        
        print("\n" + "=" * 60)
        print("📊 RÉSUMÉ DES TESTS")
        print("=" * 60)
        print(f"Total: {total}")
        print(f"Réussis: {passed}")
        print(f"Échecs: {total - passed}")
        print(f"Taux de réussite: {self.results['summary']['success_rate']:.1f}%")
        
        if passed == total:
            print("\n🎉 TOUS LES TESTS SONT RÉUSSIS !")
            print("✅ Le module mairie_fiscalite est prêt pour l'installation")
        else:
            print(f"\n⚠️ {total - passed} test(s) ont échoué")
            print("❌ Veuillez corriger les problèmes avant l'installation")
        
        return passed == total
    
    def save_report(self):
        """Sauvegarde le rapport de tests"""
        report_file = 'test_report.json'
        with open(report_file, 'w', encoding='utf-8') as f:
            json.dump(self.results, f, indent=2, ensure_ascii=False)
        
        print(f"\n📄 Rapport sauvegardé dans: {report_file}")


def main():
    """Fonction principale"""
    # Changer vers le répertoire du module
    script_dir = os.path.dirname(os.path.abspath(__file__))
    module_dir = os.path.dirname(script_dir)
    os.chdir(module_dir)
    
    print(f"📁 Répertoire de travail: {os.getcwd()}")
    
    # Exécuter les tests
    runner = FiscaliteTestRunner()
    success = runner.run_all_tests()
    runner.save_report()
    
    # Code de sortie
    sys.exit(0 if success else 1)


if __name__ == '__main__':
    main()
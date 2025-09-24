# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError, UserError
from datetime import datetime, timedelta
import json
import re
import logging

_logger = logging.getLogger(__name__)


class RechercheJurisprudentielle(models.Model):
    _name = 'cour.supreme.recherche.jurisprudence'
    _description = 'Recherche jurisprudentielle'
    _order = 'date_recherche desc'

    # Critères de recherche
    terme_recherche = fields.Char(
        string='Terme de recherche',
        required=True,
        help="Terme ou expression recherchée"
    )
    
    recherche_avancee = fields.Boolean(
        string='Recherche avancée',
        default=False
    )
    
    # Filtres de recherche
    chambre_ids = fields.Many2many(
        'cour.supreme.formation',
        'recherche_chambre_rel',
        'recherche_id',
        'chambre_id',
        string='Chambres'
    )
    
    type_arret_ids = fields.Many2many(
        'cour.supreme.arret',
        'recherche_type_arret_rel',
        'recherche_id',
        'arret_id',
        string='Types d\'arrêt',
        domain="[('type_arret', '!=', False)]"
    )
    
    date_debut = fields.Date(
        string='Date de début',
        help="Date de début de la période de recherche"
    )
    
    date_fin = fields.Date(
        string='Date de fin',
        help="Date de fin de la période de recherche"
    )
    
    magistrat_ids = fields.Many2many(
        'res.users',
        'recherche_magistrat_rel',
        'recherche_id',
        'magistrat_id',
        string='Magistrats',
        domain="[('grade', '!=', False)]"
    )
    
    mots_cles = fields.Char(
        string='Mots-clés',
        help="Mots-clés séparés par des virgules"
    )
    
    references_juridiques = fields.Char(
        string='Références juridiques',
        help="Articles de loi, codes, etc."
    )
    
    # Options de recherche
    recherche_exacte = fields.Boolean(
        string='Recherche exacte',
        default=False,
        help="Recherche de l'expression exacte"
    )
    
    recherche_phonetique = fields.Boolean(
        string='Recherche phonétique',
        default=False,
        help="Recherche phonétique (sons similaires)"
    )
    
    inclure_synonymes = fields.Boolean(
        string='Inclure les synonymes',
        default=True,
        help="Inclure les synonymes dans la recherche"
    )
    
    # Résultats
    nb_resultats = fields.Integer(
        string='Nombre de résultats',
        default=0,
        help="Nombre total de résultats trouvés"
    )
    
    resultats_ids = fields.Many2many(
        'cour.supreme.arret',
        'recherche_resultat_rel',
        'recherche_id',
        'arret_id',
        string='Résultats'
    )
    
    # Métadonnées
    user_id = fields.Many2one(
        'res.users',
        string='Utilisateur',
        default=lambda self: self.env.user,
        required=True
    )
    
    date_recherche = fields.Datetime(
        string='Date de recherche',
        default=fields.Datetime.now,
        required=True
    )
    
    duree_recherche = fields.Float(
        string='Durée (secondes)',
        help="Durée de la recherche en secondes"
    )
    
    # Sauvegarde et partage
    sauvegardee = fields.Boolean(
        string='Recherche sauvegardée',
        default=False
    )
    
    nom_sauvegarde = fields.Char(
        string='Nom de la sauvegarde',
        help="Nom pour identifier cette recherche sauvegardée"
    )
    
    partagee = fields.Boolean(
        string='Recherche partagée',
        default=False
    )
    
    # Alertes
    alerte_active = fields.Boolean(
        string='Alerte active',
        default=False,
        help="Recevoir des alertes pour de nouveaux résultats"
    )
    
    frequence_alerte = fields.Selection([
        ('quotidienne', 'Quotidienne'),
        ('hebdomadaire', 'Hebdomadaire'),
        ('mensuelle', 'Mensuelle'),
    ], string='Fréquence d\'alerte', default='hebdomadaire')

    def action_rechercher(self):
        """Exécute la recherche jurisprudentielle"""
        self.ensure_one()
        
        start_time = datetime.now()
        
        try:
            # Construire la requête de recherche
            domain = self._construire_domaine_recherche()
            
            # Exécuter la recherche
            resultats = self.env['cour.supreme.arret'].search(domain)
            
            # Filtrer et trier les résultats
            resultats_filtres = self._filtrer_resultats(resultats)
            resultats_tries = self._trier_resultats(resultats_filtres)
            
            # Calculer la durée
            end_time = datetime.now()
            duree = (end_time - start_time).total_seconds()
            
            # Enregistrer les résultats
            self.write({
                'resultats_ids': [(6, 0, resultats_tries.ids)],
                'nb_resultats': len(resultats_tries),
                'duree_recherche': duree,
            })
            
            # Enregistrer dans l'historique
            self._enregistrer_historique()
            
            return {
                'type': 'ir.actions.act_window',
                'name': _('Résultats de recherche'),
                'res_model': 'cour.supreme.recherche.jurisprudence',
                'res_id': self.id,
                'view_mode': 'form',
                'target': 'current',
                'context': {'show_results': True},
            }
            
        except Exception as e:
            _logger.error(f"Erreur lors de la recherche: {e}")
            raise UserError(_("Erreur lors de la recherche: %s") % str(e))

    def _construire_domaine_recherche(self):
        """Construit le domaine de recherche Odoo"""
        domain = [('statut', 'in', ['publie', 'archive'])]  # Seuls les arrêts publiés
        
        # Recherche textuelle
        if self.terme_recherche:
            if self.recherche_exacte:
                # Recherche exacte dans tous les champs texte
                domain.append('|')
                domain.append('|')
                domain.append('|')
                domain.append('|')
                domain.append(('titre', 'ilike', self.terme_recherche))
                domain.append(('expose_faits', 'ilike', self.terme_recherche))
                domain.append(('moyens_parties', 'ilike', self.terme_recherche))
                domain.append(('motivation', 'ilike', self.terme_recherche))
                domain.append(('dispositif', 'ilike', self.terme_recherche))
            else:
                # Recherche par mots-clés
                mots = self.terme_recherche.split()
                for mot in mots:
                    domain.append('|')
                    domain.append('|')
                    domain.append('|')
                    domain.append('|')
                    domain.append(('titre', 'ilike', mot))
                    domain.append(('expose_faits', 'ilike', mot))
                    domain.append(('moyens_parties', 'ilike', mot))
                    domain.append(('motivation', 'ilike', mot))
                    domain.append(('dispositif', 'ilike', mot))
        
        # Filtres par chambre
        if self.chambre_ids:
            chambres = self.chambre_ids.mapped('chambre')
            domain.append(('chambre', 'in', chambres))
        
        # Filtres par dates
        if self.date_debut:
            domain.append(('date_arret', '>=', self.date_debut))
        
        if self.date_fin:
            domain.append(('date_arret', '<=', self.date_fin))
        
        # Filtres par magistrats
        if self.magistrat_ids:
            domain.append('|')
            domain.append('|')
            domain.append(('president_id', 'in', self.magistrat_ids.ids))
            domain.append(('rapporteur_id', 'in', self.magistrat_ids.ids))
            domain.append(('magistrat_ids', 'in', self.magistrat_ids.ids))
        
        # Filtres par mots-clés
        if self.mots_cles:
            mots_cles = [mk.strip() for mk in self.mots_cles.split(',')]
            for mot_cle in mots_cles:
                domain.append(('mots_cles', 'ilike', mot_cle))
        
        # Filtres par références juridiques
        if self.references_juridiques:
            domain.append(('references_juridiques', 'ilike', self.references_juridiques))
        
        return domain

    def _filtrer_resultats(self, resultats):
        """Filtre les résultats selon des critères avancés"""
        if not self.recherche_avancee:
            return resultats
        
        resultats_filtres = resultats
        
        # Filtrage par pertinence
        if self.terme_recherche:
            resultats_avec_score = []
            for arret in resultats_filtres:
                score = self._calculer_score_pertinence(arret)
                if score > 0:
                    resultats_avec_score.append((arret, score))
            
            # Trier par score et garder seulement les arrêts
            resultats_avec_score.sort(key=lambda x: x[1], reverse=True)
            resultats_filtres = self.env['cour.supreme.arret'].browse([r[0].id for r in resultats_avec_score])
        
        return resultats_filtres

    def _calculer_score_pertinence(self, arret):
        """Calcule un score de pertinence pour un arrêt"""
        score = 0
        terme_lower = self.terme_recherche.lower()
        
        # Score basé sur la présence du terme dans différents champs
        if arret.titre and terme_lower in arret.titre.lower():
            score += 10
        
        if arret.mots_cles and terme_lower in arret.mots_cles.lower():
            score += 8
        
        if arret.resume and terme_lower in arret.resume.lower():
            score += 6
        
        # Contenu déchiffré pour la recherche
        expose_faits = arret._get_decrypted_field('expose_faits') or ''
        if terme_lower in expose_faits.lower():
            score += 4
        
        motivation = arret._get_decrypted_field('motivation') or ''
        if terme_lower in motivation.lower():
            score += 5
        
        dispositif = arret._get_decrypted_field('dispositif') or ''
        if terme_lower in dispositif.lower():
            score += 7
        
        return score

    def _trier_resultats(self, resultats):
        """Trie les résultats par pertinence et date"""
        # Pour l'instant, tri simple par date décroissante
        return resultats.sorted('date_arret', reverse=True)

    def _enregistrer_historique(self):
        """Enregistre la recherche dans l'historique"""
        # Créer un enregistrement d'historique
        self.env['cour.supreme.recherche.historique'].create({
            'user_id': self.user_id.id,
            'terme_recherche': self.terme_recherche,
            'nb_resultats': self.nb_resultats,
            'duree_recherche': self.duree_recherche,
            'date_recherche': self.date_recherche,
        })

    def action_sauvegarder(self):
        """Sauvegarde la recherche"""
        self.ensure_one()
        
        if not self.nom_sauvegarde:
            return {
                'type': 'ir.actions.act_window',
                'name': _('Sauvegarder la recherche'),
                'res_model': 'cour.supreme.recherche.sauvegarde.wizard',
                'view_mode': 'form',
                'target': 'new',
                'context': {'default_recherche_id': self.id},
            }
        
        self.write({'sauvegardee': True})
        
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Recherche sauvegardée'),
                'message': _('La recherche a été sauvegardée avec succès'),
                'type': 'success',
            }
        }

    def action_creer_alerte(self):
        """Crée une alerte pour cette recherche"""
        self.ensure_one()
        
        self.write({'alerte_active': True})
        
        # Programmer la tâche d'alerte
        self._programmer_alerte()
        
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Alerte créée'),
                'message': _('Vous recevrez des alertes pour de nouveaux résultats'),
                'type': 'success',
            }
        }

    def _programmer_alerte(self):
        """Programme les alertes automatiques"""
        # Cette méthode sera implémentée avec le système de tâches cron
        pass

    def action_exporter_resultats(self):
        """Exporte les résultats de recherche"""
        self.ensure_one()
        
        if not self.resultats_ids:
            raise UserError(_("Aucun résultat à exporter"))
        
        return {
            'type': 'ir.actions.act_window',
            'name': _('Exporter les résultats'),
            'res_model': 'cour.supreme.recherche.export.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {'default_recherche_id': self.id},
        }

    def action_partager(self):
        """Partage la recherche avec d'autres utilisateurs"""
        self.ensure_one()
        
        return {
            'type': 'ir.actions.act_window',
            'name': _('Partager la recherche'),
            'res_model': 'cour.supreme.recherche.partage.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {'default_recherche_id': self.id},
        }

    @api.model
    def get_recherches_populaires(self, limit=10):
        """Retourne les recherches les plus populaires"""
        query = """
        SELECT terme_recherche, COUNT(*) as nb_recherches
        FROM cour_supreme_recherche_jurisprudence
        WHERE date_recherche >= NOW() - INTERVAL '30 days'
        GROUP BY terme_recherche
        ORDER BY nb_recherches DESC
        LIMIT %s
        """
        
        self.env.cr.execute(query, (limit,))
        return self.env.cr.fetchall()

    @api.model
    def get_suggestions_recherche(self, terme_partiel):
        """Retourne des suggestions de recherche"""
        if len(terme_partiel) < 3:
            return []
        
        # Rechercher dans les termes précédents
        recherches = self.search([
            ('terme_recherche', 'ilike', f'%{terme_partiel}%')
        ], limit=10, order='date_recherche desc')
        
        suggestions = list(set(recherches.mapped('terme_recherche')))
        
        # Ajouter des suggestions basées sur les mots-clés des arrêts
        arrets = self.env['cour.supreme.arret'].search([
            ('mots_cles', 'ilike', f'%{terme_partiel}%')
        ], limit=5)
        
        for arret in arrets:
            if arret.mots_cles:
                mots_cles = [mk.strip() for mk in arret.mots_cles.split(',')]
                for mot_cle in mots_cles:
                    if terme_partiel.lower() in mot_cle.lower():
                        suggestions.append(mot_cle)
        
        return list(set(suggestions))[:10]

    def name_get(self):
        """Affichage personnalisé du nom"""
        result = []
        for recherche in self:
            name = recherche.terme_recherche
            if recherche.nom_sauvegarde:
                name = f"{recherche.nom_sauvegarde} ({recherche.terme_recherche})"
            result.append((recherche.id, name))
        return result


class RechercheHistorique(models.Model):
    _name = 'cour.supreme.recherche.historique'
    _description = 'Historique des recherches'
    _order = 'date_recherche desc'

    user_id = fields.Many2one(
        'res.users',
        string='Utilisateur',
        required=True
    )
    
    terme_recherche = fields.Char(
        string='Terme recherché',
        required=True
    )
    
    nb_resultats = fields.Integer(
        string='Nombre de résultats',
        default=0
    )
    
    duree_recherche = fields.Float(
        string='Durée (secondes)'
    )
    
    date_recherche = fields.Datetime(
        string='Date de recherche',
        required=True
    )

    @api.model
    def nettoyer_historique(self, jours_conservation=90):
        """Nettoie l'historique ancien (méthode cron)"""
        date_limite = fields.Datetime.now() - timedelta(days=jours_conservation)
        
        historique_ancien = self.search([
            ('date_recherche', '<', date_limite)
        ])
        
        nb_supprimes = len(historique_ancien)
        historique_ancien.unlink()
        
        _logger.info(f"Nettoyage historique: {nb_supprimes} enregistrements supprimés")


class StatistiquesRecherche(models.Model):
    _name = 'cour.supreme.recherche.statistiques'
    _description = 'Statistiques de recherche'
    _auto = False

    terme_recherche = fields.Char(string='Terme')
    nb_recherches = fields.Integer(string='Nombre de recherches')
    nb_resultats_moyen = fields.Float(string='Résultats moyens')
    duree_moyenne = fields.Float(string='Durée moyenne')
    derniere_recherche = fields.Datetime(string='Dernière recherche')

    def init(self):
        """Crée la vue SQL pour les statistiques"""
        tools.drop_view_if_exists(self.env.cr, self._table)
        self.env.cr.execute("""
            CREATE OR REPLACE VIEW %s AS (
                SELECT
                    ROW_NUMBER() OVER () AS id,
                    terme_recherche,
                    COUNT(*) AS nb_recherches,
                    AVG(nb_resultats) AS nb_resultats_moyen,
                    AVG(duree_recherche) AS duree_moyenne,
                    MAX(date_recherche) AS derniere_recherche
                FROM cour_supreme_recherche_historique
                GROUP BY terme_recherche
            )
        """ % self._table)
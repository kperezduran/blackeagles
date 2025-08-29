# -*- coding: utf-8 -*-
import logging
_logger = logging.getLogger(__name__)
import io
from odoo import models, fields, api

try:
    import xlwt
except ImportError:
    _logger.debug('Cannot `import xlwt`.')

try:
    import cStringIO
except ImportError:
    _logger.debug('Cannot `import cStringIO`.')

try:
    import base64
except ImportError:
    _logger.debug('Cannot `import base64`.')


class TeamProgrammation(models.TransientModel):
    _name = "team.programmation.wizard"

    @api.model
    def get_default_member_ids(self):
        return self.env['club.member'].search([('team_ids', 'in', self._context.get('default_team_id', None)),('member_type', '=', 'member')]).ids

    name = fields.Char(required=True, tracking=True, string="Nom de l'événement")
    event_type = fields.Selection([('eat', 'Repas'),
                                   ('training', 'Entraînement'),
                                   ('championship', 'Match de championnat'),
                                   ('cup', 'Match de Coupe'),
                                   ('friendly', 'Match Amical'),
                                   ('tournament', 'Tournoi'),
                                   ('other', 'Autre')], string="Type d'événement", required=True)
    team_id = fields.Many2one('club.team', string='Équipes', domain="[('team_type', '=', 'club')]")
    # adresse = fields.
    monday = fields.Boolean(string='Lundi')
    tuesday = fields.Boolean(string='Mardi')
    wednesday = fields.Boolean(string='Mercredi')
    thursday = fields.Boolean(string='Jeudi')
    friday = fields.Boolean(string='Vendredi')
    saturday = fields.Boolean(string='Samedi')
    sunday = fields.Boolean(string='Dimanche')
    street = fields.Char('Rue')
    street2 = fields.Char('Rue suite')
    street_number = fields.Char('Numéro de rue')
    city = fields.Char('Ville')
    zipcode = fields.Char('Code postal')
    pays = fields.Char('Pays')
    adversary = fields.Many2one('club.team', string='Equipe Adverse', domain="[('team_type', '=', 'adverse')]")
    division = fields.Char('Division')
    nr_day = fields.Char('Numéro de journée')
    nr_meet = fields.Char('Numéro de rencontre')
    nr_turn = fields.Char('Nom du tour')
    informations_extra = fields.Char('Information complémentaire')
    location_type = fields.Selection([('domicile', 'Domicile'),
                                    ('exterior', 'Extérieur')], string="Lieu d'événement")
    location_rdv = fields.Char('Lieu de rendez-vous')
    location_hours = fields.Datetime(string='Heure de rendez-vous')
    convo_automatic = fields.Boolean('Convoquer tout le monde', default=True)

    recurrence = fields.Selection([('unique', 'Événement unique'),
                                   ('recurrence', 'Événements récurrents')], string="Récurrence", required=True, default='unique')
    date = fields.Date(string='Date')
    date_from = fields.Date(string='Date début')
    date_to = fields.Date(string='Date fin', )
    convocation_automatique = fields.Boolean(string='Convocation automatique', default=False)
    member_ids = fields.Many2many('club.member', 'member_wizard_rel', string='Membres convoqués', default=get_default_member_ids, domain="[('team_ids', '=', team_id)]")
    hours_date = fields.Boolean(string='Définir les plages horaires', default=False)
    time_from = fields.Float(string='De')
    time_to = fields.Float(string='À')

    @api.onchange('convo_automatic','team_id')
    def on_change_convo_automatic_member(self):
        if self.convo_automatic:
            self.member_ids = self.env['club.member'].search([('team_ids', 'in', (self.team_id.id)),('member_type', '=', 'member')]).ids
        else:
            self.member_ids = None

    def make_programmation(self):
        for program in self:
            if program.recurrence == 'unique':
                Event = self.env['club.team_event']
                new_event = Event.create({
                'name': program.name,
                'event_type': program.event_type,
                'team_id': program.team_id.id,
                'member_ids':  [(6, 0, program.member_ids.ids)],
                'day_week': str(program.date.weekday()),
                'date': program.date,
                'street': program.street,
                'street_number': program.street_number,
                'city': program.city,
                'location_type': program.location_type,
                'location_rdv': program.location_rdv,
                'location_hours': program.location_hours,
                'zipcode': program.zipcode,
                'pays': program.pays,
                'adversary': program.adversary,
                'division': program.division,
                'nr_day': program.nr_day,
                'nr_meet': program.nr_meet,
                'nr_turn': program.nr_turn,
                'informations_extra': program.informations_extra,
                'hours_date': program.hours_date,
                'time_from': program.time_from,
                'time_to': program.time_to
                })
                return {
                    'name': 'Programmes',
                    'view_mode': 'tree,form,calendar',
                    'views': [(self.env.ref('an_ClubMgnt.view_club_team_event_list').id, 'tree'),
                              (self.env.ref('an_ClubMgnt.view_club_team_event_form').id, 'form'),
                              (self.env.ref('an_ClubMgnt.view_club_team_event_calendar').id, 'calendar')],
                    'res_model': 'club.team_event',
                    'type': 'ir.actions.act_window',
                    'target': 'current',
                    'domain': [('team_id', '=', program.team_id.id)],
                    'context': {'default_team_id': program.team_id.id}
                }
            elif program.recurrence == 'unique':
                Event = self.env['club.recurrence']
                new_event = Event.create({
                'name': program.name,
                'event_type': program.event_type,
                'team_id': program.team_id.id,
                'member_ids':  [(6, 0, program.member_ids.ids)],
                'date': program.date,
                'day_week': str(program.date.weekday()),

                'street': program.street,
                'street_number': program.street_number,
                'city': program.city,
                'zipcode': program.zipcode,
                'pays': program.pays,
                'adversary': program.adversary,
                'division': program.division,
                'nr_day': program.nr_day,
                'nr_meet': program.nr_meet,
                'nr_turn': program.nr_turn,
                'informations_extra': program.informations_extra,
                'hours_date': program.hours_date,
                'time_from': program.time_from,
                'time_to': program.time_to
                })
                return {
                    'name': 'Programmes',
                    'view_mode': 'tree,form,calendar',
                    'views': [(self.env.ref('an_ClubMgnt.view_club_team_event_list').id, 'tree'),
                              (self.env.ref('an_ClubMgnt.view_club_team_event_form').id, 'form'),
                              (self.env.ref('an_ClubMgnt.view_club_team_event_calendar').id, 'calendar')],
                    'res_model': 'club.team_event',
                    'type': 'ir.actions.act_window',
                    'target': 'current',
                    'domain': [('team_id', '=', program.team_id.id)],
                    'context': {'default_team_id': program.team_id.id}
                }
            else:
                return False
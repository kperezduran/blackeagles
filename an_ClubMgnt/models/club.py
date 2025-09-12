# -*- coding: utf-8 -*-
import logging
_logger = logging.getLogger(__name__)

from odoo import api, fields, models, _
from dateutil.relativedelta import relativedelta
from datetime import date, datetime
from odoo.tools.misc import formatLang, format_date, get_lang
from odoo.exceptions import UserError, ValidationError
from urllib import parse

import datetime

try:
    import base64
except ImportError:
    _logger.debug('Cannot `import base64`.')


class ClubTrainingRoom(models.Model):
    _name = 'club.training_room'
    _description = "Salle entrainement"
    _inherit = ["mail.thread", "mail.activity.mixin"]

    name = fields.Char(required=True, tracking=True)
    event_ids = fields.One2many('club.training_event', 'room_id')

    def open_calendar(self):
        self.ensure_one()
        return {
            'name': _('Calendrier de la salle'),
            'view_mode': 'calendar,tree,form',
            'views': [(self.env.ref('an_ClubMgnt.view_club_training_event_calendar').id, 'calendar'),(self.env.ref('an_ClubMgnt.view_club_training_event_list').id, 'tree'),(self.env.ref('an_ClubMgnt.view_club_training_event_form').id, 'form')],
            'res_model': 'club.training_event',
            'type': 'ir.actions.act_window',
            'target': 'current',
            'domain': [('room_id', '=', self.id)],
            'context': {'default_room_id': self.id}
        }


class ClubTrainingEvent(models.Model):
    _name = 'club.training_event'
    _description = "Salle entrainement calendrier"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = 'day_week asc, time_from asc'

    name = fields.Char(tracking=True, string="Nom de l'événement", compute="_compute_name")
    web_name = fields.Char(string="Nom web")
    day_week = fields.Selection([('1', 'Lundi'),
                                    ('2', 'Mardi'),
                                    ('3', 'Mercredi'),
                                    ('4', 'Jeudi'),
                                    ('5', 'Vendredi'),
                                    ('6', 'Samedi'),
                                    ('7', 'Dimance')], string="Jour de la semaine", required=True)
    team_id = fields.Many2one('club.team', string='Équipes', domain="[('team_type', '=', 'club')]", required=True)
    room_id = fields.Many2one('club.training_room', string="Salle d'entrainement", required=True)
    time_from = fields.Float(string='De', required=True)
    time_to = fields.Float(string='À', required=True)
    date_from = fields.Datetime(string='date', compute="_compute_datetime")
    date_to = fields.Datetime(string='date', compute="_compute_datetime")

    @api.depends('time_to','time_from','day_week')
    def _compute_datetime(self):
        for training in self:
            time_from = datetime.timedelta(hours=training.time_from-1)
            time_to = datetime.timedelta(hours=training.time_to-1)
            if training.day_week == '1':
                training.date_from = format_date(self.env, fields.Datetime.from_string('2022-11-28'))
                training.date_from += time_from
                training.date_to = format_date(self.env, fields.Datetime.from_string('2022-11-28'))
                training.date_to += time_to
            elif training.day_week == '2':
                training.date_from = format_date(self.env, fields.Datetime.from_string('2022-11-29'))
                training.date_from += time_from
                training.date_to = format_date(self.env, fields.Datetime.from_string('2022-11-29'))
                training.date_to += time_to
            elif training.day_week == '3':
                training.date_from = format_date(self.env, fields.Datetime.from_string('2022-11-30'))
                training.date_from += time_from
                training.date_to = format_date(self.env, fields.Datetime.from_string('2022-11-30'))
                training.date_to += time_to
            elif training.day_week == '4':
                training.date_from = format_date(self.env, fields.Datetime.from_string('2022-12-01'))
                training.date_from += time_from
                training.date_to = format_date(self.env, fields.Datetime.from_string('2022-12-01'))
                training.date_to += time_to
            elif training.day_week == '5':
                training.date_from = format_date(self.env, fields.Datetime.from_string('2022-12-02'))
                training.date_from += time_from
                training.date_to = format_date(self.env, fields.Datetime.from_string('2022-12-02'))
                training.date_to += time_to
            elif training.day_week == '6':
                training.date_from = format_date(self.env, fields.Datetime.from_string('2022-12-03'))
                training.date_from += time_from
                training.date_to = format_date(self.env, fields.Datetime.from_string('2022-12-03'))
                training.date_to += time_to
            elif training.day_week == '7':
                training.date_from = format_date(self.env, fields.Datetime.from_string('2022-12-04'))
                training.date_from += time_from
                training.date_to = format_date(self.env, fields.Datetime.from_string('2022-12-04'))
                training.date_to += time_to

    @api.depends('team_id')
    def _compute_name(self):
        for training in self:
            training.name = 'Equipes: ' + str(training.team_id.name)


class ClubClub(models.Model):
    _name = 'club.club'
    _description = "Club"
    _inherit = ["mail.thread", "mail.activity.mixin"]

    name = fields.Char(required=True, tracking=True)
    team_ids = fields.One2many('club.team', 'club_id', string='Équipes')
    member_ids = fields.One2many('club.member', 'club_id', string='Membres')
    division = fields.Char('Division')
    street = fields.Char('Rue')
    street2 = fields.Char('Rue suite')
    street_number = fields.Char('Numéro de rue')
    city = fields.Char('Ville')
    zipcode = fields.Char('Code postal')
    pays = fields.Char('Pays')


class ClubTeam(models.Model):
    _name = 'club.team'
    _description = "Club's Team"
    _inherit = ["mail.thread", "mail.activity.mixin"]

    name = fields.Char(required=True, tracking=True)
    image_club = fields.Binary(string="Photo d'équipe")
    icon_club = fields.Binary(string="Logo")
    club_id = fields.Many2one('club.club', string='Club')
    room_id = fields.One2many('club.training_event', 'team_id', string="Calendrier salles")
    event_ids = fields.One2many('club.team_event', 'team_id', string="Programme")
    member_ids = fields.Many2many('club.member', 'member_team_rel', string='Joueurs', domain="[('member_type', '=', 'member')]")
    trainer_ids = fields.Many2many('club.member', 'trainer_team_rel', string='Entraineurs', domain="[('member_type', '=', 'trainer')]")
    staff_ids = fields.Many2many('club.member', 'staff_team_rel', string='Staffs', domain="[('member_type', '=', 'staff')]")
    street = fields.Char(related="club_id.street",string='Rue')
    street2 = fields.Char(related="club_id.street2",string='Rue suite')
    street_number = fields.Char(related="club_id.street_number",string='Numéro de rue')
    city = fields.Char(related="club_id.city",string='Ville')
    zipcode = fields.Char(related="club_id.zipcode",string='Code postal')
    pays = fields.Char(related="club_id.pays",string='Pays')
    division = fields.Char('Division')
    sex = fields.Selection([('male', 'Homme'),
                            ('female', 'Femme'),
                            ('mix', 'Mixte')], string="Sexe")
    team_type = fields.Selection([('club', 'Équipes du club'),
                            ('adverse', 'Équipes Adverse')], string="Type d'équipe")

    def action_create_programmation_views(self):
        self.ensure_one()
        return {
            'name': _('Créer un programme'),
            'view_mode': 'form',
            'views': [(self.env.ref('an_ClubMgnt.team_programmation_wizard_form').id, 'form')],
            'res_model': 'team.programmation.wizard',
            'type': 'ir.actions.act_window',
            'target': 'new',
            'domain': [('team_id', '=', self.id)],
            'context': {'default_team_id': self.id}
        }

    def action_open_training_views(self):
        self.ensure_one()
        return {
            'name': _('Calendrie entrainements'),
            'view_mode': 'tree,form,calendar',
            'views': [(self.env.ref('an_ClubMgnt.view_club_training_event_list').id, 'tree'),(self.env.ref('an_ClubMgnt.view_club_training_event_form').id, 'form'),(self.env.ref('an_ClubMgnt.view_club_training_event_calendar').id, 'calendar')],
            'res_model': 'club.training_event',
            'type': 'ir.actions.act_window',
            'target': 'current',
            'domain': [('team_id', '=', self.id)],
            'context': {'default_team_id': self.id}
        }

    def action_open_programmations_views(self):
        self.ensure_one()
        return {
            'name': _('Programmes du club'),
            'view_mode': 'tree,form,calendar',
            'views': [(self.env.ref('an_ClubMgnt.view_club_team_event_list').id, 'tree'), (self.env.ref('an_ClubMgnt.view_club_team_event_form').id, 'form'), (self.env.ref('an_ClubMgnt.view_club_team_event_calendar').id, 'calendar')],
            'res_model': 'club.team_event',
            'type': 'ir.actions.act_window',
            'target': 'current',
            'domain': [('team_id', '=', self.id)],
            'context': {'default_team_id': self.id}
        }

    def action_open_coordonnees_views(self):
        self.ensure_one()
        return {
            'name': _('Coordonnées'),
            'view_mode': 'tree,form',
            'views': [(self.env.ref('an_ClubMgnt.view_club_member_coordonnee_list').id, 'tree'), (self.env.ref('an_ClubMgnt.view_club_member_form').id, 'form')],
            'res_model': 'club.member',
            'type': 'ir.actions.act_window',
            'target': 'current',
            'domain': [('team_ids', 'in', (self.id))],
            'context': {'default_team_ids': [(4,self.id)]}
        }


class MemberCategoryCalendar(models.Model):
    _name = 'member.category_calendar'

    shour_from = fields.Char(compute="_compute_hours_string")
    shour_to = fields.Char(compute="_compute_hours_string")
    sdate_from = fields.Datetime(string='x', default='2022-12-01 00:00:00')
    sdate_to = fields.Datetime(string='x', default='2022-12-01 00:00:00')



# TODO role team member
# class ClubTeamEvent(models.Model):
#     _name = 'club.team_event'
#     _description = "Club's Team Event"
#     _inherit = ["mail.thread", "mail.activity.mixin"]
#     _order = 'date asc'



class ClubTeamEvent(models.Model):
    _name = 'club.team_event'
    _description = "Club's Team Event"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = 'date asc'

    @api.model
    def get_default_member_ids(self):
        return self.env['club.member'].search([('team_ids', 'in', self.team_id.id),('member_type', '=', 'member')]).ids

    name = fields.Char(tracking=True, string="Nom de l'événement", compute='_compute_name')
    event_type = fields.Selection([('eat', 'Repas'),
                                    # ('training', 'Entraînement'),
                                    ('championship', 'Match de championnat'),
                                    ('cup', 'Match de Coupe'),
                                    ('friendly', 'Match Amical'),
                                    ('tournament', 'Tournoi'),
                                    ('other', 'Autre')], string="Type d'événement", required=True)

    day_week = fields.Selection([('1', 'Lundi'),
                                    ('2', 'Mardi'),
                                    ('3', 'Mercredi'),
                                    ('4', 'Jeudi'),
                                    ('5', 'Vendredi'),
                                    ('6', 'Samedi'),
                                    ('7', 'Dimance')], string="Jour de la semaine")
    team_id = fields.Many2one('club.team', string='Équipes', domain="[('team_type', '=', 'club')]")
    room_id = fields.Many2one('club.training_room', string="Salle d'entrainement")
    location_type = fields.Selection([('domicile', 'Domicile'),
                                    ('exterior', 'Extérieur')], string="Lieu d'événement")
    location_rdv = fields.Char('Lieu de rendez-vous')
    location_hours = fields.Datetime(string='Heure de rendez-vous')

    street = fields.Char('Rue')
    street2 = fields.Char('Rue suite')
    street_number = fields.Char('Numéro de rue')
    city = fields.Char('Ville')
    zipcode = fields.Char('Code postal')
    pays = fields.Char('Pays')
    score = fields.Char('Score', size=7, default='0 - 0')
    convo_automatic = fields.Boolean('Convoquer tout le monde', default=True)
    mail_convo = fields.Char('adresses à envoyer', compute='_compute_mail_convo')
    mail_reminder = fields.Char('adresses à envoyer', compute='_compute_mail_reminder')
    member_ids = fields.Many2many('club.member', 'member_team_event_rel', string='Membres convoqués', default=get_default_member_ids)
    member_present_ids = fields.Many2many('club.member', 'member_present_event_rel', string='Présences confirmés')

    adversary = fields.Many2one('club.team', string='Equipe Adverse', domain="[('team_type', '=', 'adverse')]")
    division = fields.Char('Division')
    nr_day = fields.Char('Numéro de journée')
    nr_meet = fields.Char('Numéro de rencontre')
    nr_turn = fields.Char('Nom du tour')
    informations_extra = fields.Char('Information complémentaire')

    date = fields.Date(string='Date', required=True)
    hours_date = fields.Boolean(string='Définir les plages horaires', default=False)
    time_from = fields.Float(string='De')
    time_to = fields.Float(string='À')
    date_from = fields.Datetime(string='date', compute="_compute_datetime")
    date_to = fields.Datetime(string='date', compute="_compute_datetime")

    @api.onchange('convo_automatic','team_id')
    def on_change_convo_automatic_member(self):
        if self.convo_automatic:
            self.member_ids = self.env['club.member'].search([('team_ids', 'in', (self.team_id.id)),('member_type', '=', 'member')]).ids
        else:
            self.member_ids = None

    @api.depends('time_to','time_from','day_week')
    def _compute_datetime(self):
        for training in self:
            time_from = datetime.timedelta(hours=training.time_from-1)
            time_to = datetime.timedelta(hours=training.time_to-1)
            training.date_from = format_date(self.env, fields.Datetime.from_string(training.date.strftime('%Y-%m-%d')))
            training.date_from += time_from
            training.date_to = format_date(self.env, fields.Datetime.from_string(training.date.strftime('%Y-%m-%d')))
            training.date_to += time_to

    def _get_adress_google_link(self):
        for program in self:
            string_raw = str(program.street) + ' ' + str(program.street_number) + ', ' + str(program.zipcode) + ' ' + str(program.city)
            return parse.quote(string_raw)

    @api.depends('event_type','date')
    def _compute_name(self):
        for event in self:
            event.name = str(event.event_type) + ' - ' + (event.date.strftime('%Y-%m-%d') if event.date else '')

    @api.depends('member_ids')
    def _compute_mail_convo(self):
        for program in self:
            mail_to = ''
            for member in program.member_ids:
                mail_to += member.email + ';'
            program.mail_convo = mail_to[:-1]

    @api.depends('member_present_ids')
    def _compute_mail_reminder(self):
        for program in self:
            mail_to = ''
            for member in program.member_present_ids:
                mail_to += member.email + ';'
            program.mail_reminder = mail_to[:-1]

    def _find_mail_template_convo(self):
        template_id = self.env['ir.model.data'].xmlid_to_res_id('an_ClubMgnt.email_template_membre_convocation', raise_if_not_found=False)
        return template_id

    def _find_mail_template_reminder(self):
        template_id = self.env['ir.model.data'].xmlid_to_res_id('an_ClubMgnt.email_template_membre_convocation', raise_if_not_found=False)
        return template_id

    def send_convocation(self):
        ''' Opens a wizard to compose an email, with relevant mail template loaded by default '''
        self.ensure_one()
        template_id = self._find_mail_template_convo()
        lang = self.env.context.get('lang')
        template = self.env['mail.template'].browse(template_id)
        if template.lang:
            lang = template._render_lang(self.ids)[self.id]
        ctx = {
            'default_model': 'club.team_event',
            'default_res_id': self.ids[0],
            'default_use_template': bool(template_id),
            'default_template_id': template_id,
            'default_composition_mode': 'comment',
            'mark_so_as_sent': True,
            # 'custom_layout': "mail.mail_notification_paynow",
            'force_email': True,
            'model_description': self.with_context(lang=lang).name,
        }
        return {
            'type': 'ir.actions.act_window',
            'view_mode': 'form',
            'res_model': 'mail.compose.message',
            'views': [(False, 'form')],
            'view_id': False,
            'target': 'new',
            'context': ctx,
        }

    def send_reminder(self):
        ''' Opens a wizard to compose an email, with relevant mail template loaded by default '''
        self.ensure_one()
        template_id = self._find_mail_template_reminder()
        lang = self.env.context.get('lang')
        template = self.env['mail.template'].browse(template_id)
        if template.lang:
            lang = template._render_lang(self.ids)[self.id]
        ctx = {
            'default_model': 'club.team_event',
            'default_res_id': self.ids[0],
            'default_use_template': bool(template_id),
            'default_template_id': template_id,
            'default_composition_mode': 'comment',
            'mark_so_as_sent': True,
            # 'custom_layout': "mail.mail_notification_paynow",
            'force_email': True,
            'model_description': self.with_context(lang=lang).name,
        }
        return {
            'type': 'ir.actions.act_window',
            'view_mode': 'form',
            'res_model': 'mail.compose.message',
            'views': [(False, 'form')],
            'view_id': False,
            'target': 'new',
            'context': ctx,
        }


class ClubMember(models.Model):
    _name = 'club.member'
    _description = "Club's Member"
    _inherit = ["mail.thread", "mail.activity.mixin", "portal.mixin"]
    _order = 'id asc'

    active = fields.Boolean('Active', default=True)
    name = fields.Char(string='Nom', compute='_compute_name')
    photo = fields.Binary(string="Photo")
    inscription_id = fields.Many2one('club.registration', string='Inscriptions')

    member_name = fields.Char(required=True, tracking=True)
    member_surname = fields.Char(required=True, tracking=True)
    member_type = fields.Selection([('member', 'Adhérents'),
                                    ('trainer', 'Entraineur'),
                                    ('staff', 'Staff')], string="Type de membre", default='member')
    sex = fields.Selection([('male', 'Homme'),
                                    ('female', 'Femme')], string="Sexe")
    team_ids = fields.Many2many('club.team', 'member_team_rel', string='Équipes')
    club_id = fields.Many2one('club.club', string='Club')
    registration_count = fields.Integer(string='Inscriptions Total', compute='_compute_registrations_count')
    partner_id = fields.Many2one('res.partner', string='Fiche Client')
    inscription_ids = fields.One2many('club.inscription', 'member_id', string='inscriptions')
    nbr_inscription = fields.Integer(string='inscriptions', compute='_compute_inscription_count')

    category_member_ids = fields.Many2one('member.category', string='Categorie membre')
    registration_ids = fields.Many2one('event.registration', string='Inscriptions Valide')

    email = fields.Char(string='Email', store=True, tracking=11)
    phone = fields.Char(string='Téléphone', store=True, tracking=12)
    mobile = fields.Char(string='Mobile', store=True, tracking=13)

    birthday = fields.Char('Date de naissance')
    birthday2 = fields.Date('Date de naissance')
    age_member = fields.Integer(string="Âge", compute="_compute_childre_age")
    birthplace = fields.Char('Lieu de naissance')
    street = fields.Char('Rue')
    street2 = fields.Char('Rue suite')
    street_number = fields.Char('Numéro de rue')
    city = fields.Char('Ville')
    zipcode = fields.Char('Code postal')
    pays = fields.Char('Pays')
    national_register = fields.Char('N° Registre National')
    update_equipment = fields.Char('As son équipement', default=False)
    type_mutuel = fields.Char('Type de mutuelle')
    license = fields.Char('License')
    actual_club = fields.Char('Club Actuel')
    assurance = fields.Char('Assurance')
    club_event_category = fields.Selection([
        ('futsal', 'Futsal'), ('spec', 'Spécifique')], string="Type d'entraînement")
    gdpr = fields.Boolean("Autorisation GDPR")
    image_rights = fields.Boolean("Autorisation Droits à l'image")
    position_player = fields.Selection([('gardien', 'Gardien'),
                                        ('milieu', 'Milieu'),
                                        ('attaquant', 'Attaquant'),
                                        ('defenseur', 'Défenseur')], string="Position du joueur")


    actual_club = fields.Char('Club actuel')
    allergies = fields.Char('Allergies')
    pointure = fields.Selection([
        ('28-30', '28-30'),
        ('31-33', '31-33'),
        ('34-36', '34-36'),
        ('37-39', '37-39'),
        ('40-42', '40-42'),
        ('43-45', '43-45'),
        ('46-48', '46-48')], string="Pointure")
    taille = fields.Selection([
        ('116', '116 cm'),
        ('128', '128 cm'),
        ('140', '140 cm'),
        ('152', '152 cm'),
        ('164', '164 cm'),
        ('176', '176 cm'),
        ('s', 'S'),
        ('m', 'M')], string="Taille")

    def _get_portal_return_action(self):
        """ Return the action used to display orders when returning from customer portal. """
        self.ensure_one()
        return self.env.ref('an_ClubMgnt.action_club_member_form')

    def is_subscribed(self, event_id):
        """ Return the action used to display orders when returning from customer portal. """
        self.ensure_one()
        is_subscribed = False
        inscriptions = self.env['club.inscription'].search([('member_id', '=', self.id),
                                                            ('event_id', '=', event_id),
                                                            ('state', 'not in', ('draft','cancel')),
                                                            ('sale_order_line_id', '!=', None)])
        event =  self.env['club.event'].browse(event_id)
        if inscriptions and not event.not_limited:
            is_subscribed = True
        return is_subscribed

    def get_portal_url(self):
        result = super().get_portal_url()
        part1 = result.split('?')[0]
        part2 = result.split('?')[0]
        part1 = part1.replace('#', '/my/members')
        part1 += '/' + str(self.id)
        return part1 + part2

    def action_open_registrations_views(self):
        self.ensure_one()
        return {
            'name': _('Inscriptions'),
            'view_mode': 'tree',
            'views': [(self.env.ref('an_ClubMgnt.view_club_inscription_list').id, 'tree'),(self.env.ref('an_ClubMgnt.view_club_inscription_form').id, 'form')],
            'res_model': 'club.inscription',
            'type': 'ir.actions.act_window',
            'target': 'current',
            'domain': [('id', 'in', self.inscription_ids.ids)],
            'context': {}
        }

    def _compute_registrations_count(self):
        registrations = self.env['event.registration'].search_count([('id', 'in', self.registration_ids.ids)])
        self.registration_count = registrations

    def _compute_inscription_count(self):
        inscriptions = self.env['club.inscription'].search_count([('id', 'in', self.inscription_ids.ids)])
        self.nbr_inscription = inscriptions

    def _compute_childre_age(self):
        for member in self:
            if member.birthday:

                if '-' in member.birthday and ':' in member.birthday:
                    years = relativedelta(date.today(), datetime.datetime.strptime(member.birthday, '%Y-%m-%d %H:%M:%S').date()).years
                    member.age_member = int(years)
                elif '-' in member.birthday and ':' not in member.birthday :
                    years = relativedelta(date.today(), datetime.datetime.strptime(member.birthday, '%Y-%m-%d').date()).years

                    member.age_member = int(years)

                elif '/' in member.birthday:
                    years = relativedelta(date.today(), datetime.datetime.strptime(member.birthday,
                                                                                   '%d/%m/%Y').date()).years
                    member.age_member = int(years)

                else:
                    member.age_member = 0
            else:
                member.age_member = 0

    def write(self, values):
        for member in self:
            if values.get('birthday2'):
                values.update({
                    'birthday': values.get('birthday2')
                })
            res = super(ClubMember, member).write(values)
            return res

    @api.model
    def create(self, vals):
        if vals.get('birthday2'):
            vals.update({
                'birthday': vals.get('birthday2')
            })
        res = super(ClubMember, self).create(vals)
        return res

    @api.depends('member_name','member_surname')
    def _compute_name(self):
        for member in self:
            member.name = str(member.member_surname) + ' ' + str(member.member_name)


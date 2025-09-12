# -*- coding: utf-8 -*-
import logging

_logger = logging.getLogger(__name__)

from odoo import api, fields, models, tools, _, SUPERUSER_ID
from odoo.tools.translate import html_translate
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


class ClubProgramme(models.Model):
    _name = 'club.event'
    _description = "Cours"
    _order = "website_sequence asc"
    _inherit = [
        "website.seo.metadata",
        'website.published.multi.mixin',
        'website.searchable.mixin',
    ]

    def _default_product_id(self):
        product_id = self.env['product.template'].search([('detailed_type', '=', 'club_event')],
                                                         limit=1).product_variant_id.id
        return product_id

    type = fields.Selection([('annual_child', 'Annuel Enfant'), ('annual_adult', 'Annuel Adult'),
                             ('stage', 'Stage'),
                             ('cup', 'Coupe'),
                             ('after', 'After Season'),
                             ('tournament', 'Tournoi')], string="Type d'évenement", required=True)
    name = fields.Char(string="Nom de l'événement", required=True)
    title = fields.Char(string="Titre Web", required=True)
    description = fields.Char(string="Description Web", required=True)
    banner = fields.Image(string="Banner Web")
    website_sequence = fields.Integer(string="Séquence Web", default=10)
    date_start = fields.Date(string="Début", required=True)
    date_end = fields.Date(string="Fin", required=True)
    html_content = fields.Html('Contenu SiteWeb',
                               translate=html_translate,
                               sanitize_overridable=True,
                               sanitize_attributes=False,
                               sanitize_form=False)
    total_amount = fields.Float(string='Total', compute='_compute_total')
    inscription_ids = fields.One2many('club.inscription', 'event_id', string="Inscriptions")
    nbr_inscrit = fields.Integer(string='Nbr inscriptions', compute='_compute_inscription_count')
    nbr_demande = fields.Integer(string='Nbr demandes', compute='_compute_inscription_count')
    nbr_panier = fields.Integer(string='Nbr Panier', compute='_compute_inscription_count')
    payment_ids = fields.One2many("club.event_prices", "event_id", string="Plage de paiements")
    category_id = fields.One2many("club.event_category", "event_id", string="Categories")
    product_ids = fields.Many2many("product.template", "club_event_product_rel", string="Produits")
    product_id = fields.Many2one(
        'product.product', string='Product', required=True,
        domain=[("detailed_type", "=", "event")], default=_default_product_id)
    is_anderlecht = fields.Boolean('Facturation Anderlect', default=False)
    mollie_obligatoire = fields.Boolean('Uniquement paiement par Mollie', default=False)
    not_limited = fields.Boolean('Ne pas limiter les inscriptions', default=False)

    event_mail_ids = fields.One2many(
        'club_event.mail', 'event_id', string='Mail Schedule', )

    def _compute_inscription_count(self):
        inscriptions_d = self.env['club.inscription'].search(
            [('id', 'in', self.inscription_ids.ids), ('state', '=', 'draft')])
        inscriptions = self.env['club.inscription'].search_count(
            [('id', 'in', self.inscription_ids.ids), ('state', '=', 'confirm')])

        inscriptions_d = inscriptions_d.filtered(
            lambda inscript: inscript.sale_order_line_id)
        inscriptions_draft = inscriptions_d.filtered(
            lambda inscript: inscript.sale_order_line_id.order_id.state in ('sent', 'sale'))
        inscriptions_panier = inscriptions_d.filtered(
            lambda inscript: inscript.sale_order_line_id.order_id.state in ('draft'))
        self.nbr_inscrit = inscriptions
        self.nbr_demande = len(inscriptions_draft)
        self.nbr_panier = len(inscriptions_panier)

    @api.depends('inscription_ids')  # ou autres champs liés si nécessaire
    def _compute_total(self):
        for record in self:
            total = 0.0
            # Cherche les inscriptions confirmées
            confirmed_inscriptions = self.env['club.inscription'].search([
                ('id', 'in', record.inscription_ids.ids),
                ('state', '=', 'confirm')
            ])
            # Parcourt les lignes de commandes associées
            sale_orders = confirmed_inscriptions.mapped('sale_order_line_id')
            for order in sale_orders:
                total += order.price_total  # TTC
            record.total_amount = total

    def _compute_website_url(self):
        super()._compute_website_url()
        for event in self:
            if event.id:
                event.website_url = "/club_event/%s" % event.id

    def action_open_sale_order(self):
        self.ensure_one()
        confirmed_inscriptions = self.env['club.inscription'].search([
            ('id', 'in', self.inscription_ids.ids),
            ('state', '=', 'confirm')
        ])
        # Parcourt les lignes de commandes associées
        sale_orders = confirmed_inscriptions.mapped('sale_order_line_id.order_id')
        return {
            'name': _('Commandes'),
            'view_mode': 'tree',
            'views': [(self.env.ref('sale.view_order_tree').id, 'tree'),
                      (self.env.ref('sale.view_order_form').id, 'form')],
            'res_model': 'sale.order',
            'type': 'ir.actions.act_window',
            'target': 'current',
            'domain': [('id', 'in', sale_orders.ids)],
            'context': {}
        }

    def action_open_registrations_views(self):
        self.ensure_one()

        return {
            'name': _('Inscriptions'),
            'view_mode': 'tree',
            'views': [(self.env.ref('an_ClubMgnt.view_club_inscription_list').id, 'tree'),
                      (self.env.ref('an_ClubMgnt.view_club_inscription_form').id, 'form')],
            'res_model': 'club.inscription',
            'type': 'ir.actions.act_window',
            'target': 'current',
            'domain': [('id', 'in', self.inscription_ids.ids), ('state', '=', 'confirm')],
            'context': {}
        }

    def action_open_registrations_sent_views(self):
        inscriptions_draft = self.env['club.inscription'].search(
            [('id', 'in', self.inscription_ids.ids), ('state', '=', 'draft')])
        inscriptions_draft = inscriptions_draft.filtered(
            lambda inscript: inscript.sale_order_line_id.order_id.state in ('sent', 'sale'))
        self.ensure_one()
        return {
            'name': _('Demandes'),
            'view_mode': 'tree',
            'views': [(self.env.ref('an_ClubMgnt.view_club_inscription_list').id, 'tree'),
                      (self.env.ref('an_ClubMgnt.view_club_inscription_form').id, 'form')],
            'res_model': 'club.inscription',
            'type': 'ir.actions.act_window',
            'target': 'current',
            'domain': [('id', 'in', inscriptions_draft.ids), ('state', '=', 'draft')],
            'context': {}
        }

    def action_open_registrations_draft_views(self):
        inscriptions_draft = self.env['club.inscription'].search(
            [('id', 'in', self.inscription_ids.ids), ('state', '=', 'draft')])
        inscriptions_panier = inscriptions_draft.filtered(
            lambda inscript: inscript.sale_order_line_id.order_id.state == 'draft')
        self.ensure_one()
        return {
            'name': _('Panier'),
            'view_mode': 'tree',
            'views': [(self.env.ref('an_ClubMgnt.view_club_inscription_list').id, 'tree'),
                      (self.env.ref('an_ClubMgnt.view_club_inscription_form').id, 'form')],
            'res_model': 'club.inscription',
            'type': 'ir.actions.act_window',
            'target': 'current',
            'domain': [('id', 'in', inscriptions_panier.ids), ('state', '=', 'draft')],
            'context': {}
        }

    def open_event_calendars(self):
        self.ensure_one()
        domain = [('event_id', '=', self.id)]
        return {
            'name': _('Catégories'),
            'view_mode': 'tree,form',
            'views': [(self.env.ref('an_ClubMgnt.view_club_event_category_list').id, 'tree'),
                      (self.env.ref('an_ClubMgnt.view_club_event_category_form').id, 'form')],
            'res_model': 'club.event_category',
            'type': 'ir.actions.act_window',
            'target': 'current',
            'domain': domain,
            'context': {
                'default_event_id': self.id,
            },
        }

    def open_event_options(self):
        self.ensure_one()

        return {
            'name': _('Inscriptions'),
            'view_mode': 'tree',
            'views': [(self.env.ref('an_ClubMgnt.view_club_inscription_list').id, 'tree'),
                      (self.env.ref('an_ClubMgnt.view_club_inscription_form').id, 'form')],
            'res_model': 'club.inscription',
            'type': 'ir.actions.act_window',
            'target': 'current',
            'domain': [('id', 'in', self.inscription_ids.ids), ('state', '=', 'confirm')],
            'context': {
                'group_by': 'selected_option'
            }

        }


class ClubInscription(models.Model):
    _name = 'club.inscription'
    _description = "Cours Inscriptions"
    _order = "date desc"
    
    def unlink(self):
        """Override unlink method to remove related order lines when inscription is deleted,
        but only if they're not promotional lines. Also, never delete psale_order_line_id."""
        # Store the IDs of sale_order_lines to potentially delete after super call
        # This prevents recursive deletion
        sale_lines_to_check = []
        
        for inscription in self:
            # Instead of deleting the sale_order_line directly, store its ID for later
            if inscription.sale_order_line_id:
                # We'll check if we should delete this line after the inscription is deleted
                sale_lines_to_check.append(inscription.sale_order_line_id.id)
                
            # Don't delete psale_order_line_id at all - this breaks the recursion
            if inscription.psale_order_line_id:
                # Just log that we're skipping deletion to avoid recursion
                _logger.info("Skipping deletion of psale_order_line_id %s to avoid recursion", 
                            inscription.psale_order_line_id.id)
                
        # Call the standard unlink method first
        result = super(ClubInscription, self).unlink()
        
        # Now check if we need to delete any sale order lines
        # This happens after the inscription is deleted, so it won't trigger recursion
        if sale_lines_to_check:
            # Get the sale order lines that don't have any remaining inscriptions
            sale_lines = self.env['sale.order.line'].browse(sale_lines_to_check)
            for line in sale_lines:
                # Only delete if there are no more inscriptions linked to this line
                if not line.inscription_ids:
                    # Use SQL to delete directly and avoid triggering the override
                    self.env.cr.execute(
                        "DELETE FROM sale_order_line WHERE id = %s", (line.id,)
                    )
                    
        return result

    name = fields.Char(string="Nom de l'inscrit", required=True)
    state = fields.Selection([('draft', 'Brouillon Enfant'),
                              ('confirm', 'Confirmé'),
                              ('cancel', 'Annulé')], string="Statut", default='draft', required=True)
    payment_state = fields.Selection([('unpaid', 'Non Payé'),
                                      ('paid', 'Payé')], string="Statut du paiement", default='unpaid', required=True)
    date = fields.Datetime(string="Date d'inscription")
    member_id = fields.Many2one('club.member', string='Membres')
    event_id = fields.Many2one('club.event', string='Club Événement')
    sale_order_line_id = fields.Many2one('sale.order.line', string='Ligne de commande')
    psale_order_line_id = fields.Many2one('sale.order.line', string='Ligne de commande pack')
    sale_order_id = fields.Many2one(string='Commande', related="sale_order_line_id.order_id")
    category_id = fields.Many2one("club.event_category", string="Catégorie")
    category_calendar_ids = fields.Many2many("club.event_category_calendar", string="Calendriers")

    selected_option = fields.Many2many(
        comodel_name="club.event_prices",  # The related model
        relation="event_price_rel",  # The name of the relational table
        column1="event_id",  # The current model's field in the relational table
        column2="price_id",  # The related model's field in the relational table
        string="Plage de paiements"  # The field's label
    )

    member_name = fields.Char(related="member_id.member_name", string="Nom")
    member_surname = fields.Char(related="member_id.member_surname", string="Prénom")
    email = fields.Char(related="member_id.email", string="Email")
    phone = fields.Char(related="member_id.phone", string="Téléphone")
    mobile = fields.Char(related="member_id.mobile", string="Mobile")
    age_member = fields.Integer(related="member_id.age_member", string="Age")
    birthday = fields.Char(related="member_id.birthday", string='Date de naissance')
    birthday2 = fields.Date(related="member_id.birthday2", string='Date de naissance')
    pointure = fields.Selection(related="member_id.pointure", string="Pointure")
    taille = fields.Selection(related="member_id.taille", string="Taille")

    position_player = fields.Selection(related="member_id.position_player", string="Position du joueur")

    def action_create_order(self):
        self.ensure_one()

        order_model = self.env['sale.order']
        order_line_model = self.env['sale.order.line']
        product_model = self.env['product.product']

        reservation_product = product_model.browse(323)
        if not reservation_product.exists():
            raise UserError("Produit de réservation introuvable (ID 323).")

        # Construction du nom de réservation
        reservation_name = f"Inscription pour: {self.name}\n{self.event_id.name}\n"

        if self.event_id.type in ('annual_child', 'annual_adult', 'after'):
            names = ', '.join(self.category_calendar_ids.mapped('name'))
        elif self.event_id.type in ('stage', 'tournament'):
            names = ', '.join(self.selected_option.mapped('training_name'))
        else:
            names = ', '.join(self.category_calendar_ids.mapped('name'))

        reservation_name += names

        # Calcul du prix
        reservation_price = 0
        if self.event_id.type in ('annual_child', 'annual_adult', 'after'):
            payment_line = self.event_id.payment_ids.filtered(
                lambda e: e.training_days == len(self.category_calendar_ids)
            )
            if payment_line:
                reservation_price = payment_line[0].price
        elif self.event_id.type in ('stage', 'tournament'):
            reservation_price = sum(option.price for option in self.selected_option)

        # Création de la commande
        new_order = order_model.sudo().create({
            'partner_id': self.member_id.partner_id.id,
        })

        # Création de la ligne de commande
        new_order_line = order_line_model.sudo().create({
            'sequence': 1,
            'order_id': new_order.id,
            'product_id': reservation_product.id,
            'name': reservation_name,
            'product_uom_qty': 1,
            'price_unit': reservation_price,
            'product_uom': reservation_product.uom_id.id,
        })
        self.sale_order_line_id = new_order_line.id
        return new_order

    def action_update_order(self):
        self.ensure_one()
        order_model = self.env['sale.order']
        order_line_model = self.env['sale.order.line']
        product_model = self.env['product.product']

        reservation_product = product_model.browse(323)
        if not reservation_product.exists():
            raise UserError("Produit de réservation introuvable (ID 323).")

        # Construction du nom de réservation
        reservation_name = f"Inscription pour: {self.name}\n{self.event_id.name}\n"

        if self.event_id.type in ('annual_child', 'annual_adult', 'after'):
            names = ', '.join(self.category_calendar_ids.mapped('name'))
        elif self.event_id.type in ('stage', 'tournament'):
            names = ', '.join(self.selected_option.mapped('training_name'))
        else:
            names = ', '.join(self.category_calendar_ids.mapped('name'))

        reservation_name += names

        # Calcul du prix
        reservation_price = 0
        if self.event_id.type in ('annual_child', 'annual_adult', 'after'):
            payment_line = self.event_id.payment_ids.filtered(
                lambda e: e.training_days == len(self.category_calendar_ids)
            )
            if payment_line:
                reservation_price = payment_line[0].price
        elif self.event_id.type in ('stage', 'tournament'):
            reservation_price = sum(option.price for option in self.selected_option)

        self.sale_order_line_id.write({
            'sequence': 1,
            'product_id': reservation_product.id,
            'name': reservation_name,
            'product_uom_qty': 1,
            'price_unit': reservation_price,
            'product_uom': reservation_product.uom_id.id,
        })
        return self.sale_order_line_id


class ClubCategory(models.Model):
    _name = 'club.event_category'
    _description = "Cours Catégorie d'inscrits"
    _order = "sequence asc"

    name = fields.Char('Nom de la category')

    sequence = fields.Integer(string='Séquence')
    resource_calendar_ids = fields.One2many('club.event_category_calendar', 'category_id', string='Calendriers')
    inscription_ids = fields.One2many('club.inscription', 'category_id', string='Registrations')
    event_id = fields.Many2one('club.event', string='Club Événement')

    nbr_inscrit = fields.Integer(string='Nbr inscriptions', compute='_compute_inscription_count')
    nbr_demande = fields.Integer(string='Nbr demandes', compute='_compute_inscription_count')
    nbr_panier = fields.Integer(string='Nbr Panier', compute='_compute_inscription_count')

    def _compute_inscription_count(self):
        inscriptions_d = self.env['club.inscription'].search(
            [('id', 'in', self.inscription_ids.ids), ('state', '=', 'draft')])
        inscriptions = self.env['club.inscription'].search_count(
            [('id', 'in', self.inscription_ids.ids), ('state', '=', 'confirm')])
        inscriptions_draft = inscriptions_d.filtered(
            lambda inscript: inscript.sale_order_line_id.order_id.state in ('sent', 'sale'))
        inscriptions_panier = inscriptions_d.filtered(
            lambda inscript: inscript.sale_order_line_id.order_id.state == 'draft')
        self.nbr_inscrit = inscriptions
        self.nbr_demande = len(inscriptions_draft)
        self.nbr_panier = len(inscriptions_panier)

    def action_open_registrations_views(self):
        self.ensure_one()
        return {
            'name': _('Inscriptions'),
            'view_mode': 'tree',
            'views': [(self.env.ref('an_ClubMgnt.view_club_inscription_list').id, 'tree'),
                      (self.env.ref('an_ClubMgnt.view_club_inscription_form').id, 'form')],
            'res_model': 'club.inscription',
            'type': 'ir.actions.act_window',
            'target': 'current',
            'domain': [('id', 'in', self.inscription_ids.ids), ('state', '=', 'confirm')],
            'context': {}
        }

    def action_open_registrations_sent_views(self):
        self.ensure_one()
        inscriptions_draft = self.env['club.inscription'].search(
            [('id', 'in', self.inscription_ids.ids), ('state', '=', 'draft')])
        inscriptions_draft = inscriptions_draft.filtered(
            lambda inscript: inscript.sale_order_line_id.order_id.state in ('sent', 'sale'))
        return {
            'name': _('Demandes'),
            'view_mode': 'tree',
            'views': [(self.env.ref('an_ClubMgnt.view_club_inscription_list').id, 'tree'),
                      (self.env.ref('an_ClubMgnt.view_club_inscription_form').id, 'form')],
            'res_model': 'club.inscription',
            'type': 'ir.actions.act_window',
            'target': 'current',
            'domain': [('id', 'in', inscriptions_draft.ids), ('state', '=', 'draft')],
            'context': {}
        }

    def action_open_registrations_draft_views(self):
        self.ensure_one()
        inscriptions_draft = self.env['club.inscription'].search(
            [('id', 'in', self.inscription_ids.ids), ('state', '=', 'draft')])
        inscriptions_panier = inscriptions_draft.filtered(
            lambda inscript: inscript.sale_order_line_id.order_id.state in ('draft'))
        return {
            'name': _('Demandes'),
            'view_mode': 'tree',
            'views': [(self.env.ref('an_ClubMgnt.view_club_inscription_list').id, 'tree'),
                      (self.env.ref('an_ClubMgnt.view_club_inscription_form').id, 'form')],
            'res_model': 'club.inscription',
            'type': 'ir.actions.act_window',
            'target': 'current',
            'domain': [('id', 'in', inscriptions_panier.ids), ('state', '=', 'draft')],
            'context': {}
        }


class ClubCategoryCalendar(models.Model):
    _name = 'club.event_category_calendar'
    _description = "Cours Catégorie d'inscrits calendrier"
    _order = "week_day asc"

    name = fields.Text(string="Nom", compute='_compute_name')
    web_name = fields.Text(string="Website Nom")
    hour_from = fields.Float(string="Heure de début")
    hour_to = fields.Float(string="Heure de fin")
    week_day = fields.Selection([('1', 'Lundi'),
                                 ('2', 'Mardi'),
                                 ('3', 'Mercredi'),
                                 ('4', 'Jeudi'),
                                 ('5', 'Vendredi'),
                                 ('6', 'Samedi'),
                                 ('7', 'Dimanche'), ], string="Jour de la semaine")
    category_id = fields.Many2one("club.event_category", string="Catégorie")
    limit_place = fields.Integer(string="Nbr de places max.")
    count_place = fields.Integer(string="Inscrits", compute="_compute_count_place")
    registration_available = fields.Boolean(string="Inscription actif", compute="_compute_registration_available")
    registration_ids = fields.Many2many('club.inscription', string='Registrations')

    def _compute_registration_available(self):
        for calendar in self:
            if calendar.limit_place > 0:
                count_place = 0
                inscripts = calendar.registration_ids.filtered(lambda r: r.state == 'confirm')
                if inscripts:
                    count_place = len(inscripts)
                if calendar.limit_place > count_place:
                    calendar.registration_available = True
                else:
                    calendar.registration_available = False
            else:
                calendar.registration_available = True

    def _compute_count_place(self):
        for calendar in self:
            count_place = 0
            inscripts = calendar.registration_ids.filtered(lambda r: r.state == 'confirm')
            if inscripts:
                count_place = len(inscripts)
            calendar.count_place = count_place

    def _compute_name(self):
        for record in self:
            if record.week_day and record.category_id:
                day = ''
                if record.week_day == '1':
                    day = 'Lundi'
                elif record.week_day == '2':
                    day = 'Mardi'
                elif record.week_day == '3':
                    day = 'Mercredi'
                elif record.week_day == '4':
                    day = 'Jeudi'
                elif record.week_day == '5':
                    day = 'Vendredi'
                elif record.week_day == '6':
                    day = 'Samedi'
                elif record.week_day == '7':
                    day = 'Dimanche'
                hour_from_int = int(record.hour_from)
                hour_from_minutes = int((record.hour_from - hour_from_int) * 60)
                hour_to_int = int(record.hour_to)
                hour_to_minutes = int((record.hour_to - hour_to_int) * 60)
                record.name = f"{record.category_id.name} {day} de {hour_from_int}:{hour_from_minutes:02d} à {hour_to_int}:{hour_to_minutes:02d}"
            else:
                record.name = 'Calendrier brouillon'

    def _get_name(self):
        _logger = logging.getLogger(__name__)

        if not self.exists():
            _logger.warning(f"Attempted to access a deleted record with ID: {self.id}")
            return 'Calendrier inexistant'

        for record in self:
            if record.name:
                _logger.info(f"Returning name for record with ID: {record.id}")
                return record.name
            else:
                _logger.info(f"No name found for record with ID: {record.id}, returning default")
                return 'Nom non défini'

        return 'Calendrier brouillon'


class ClubEventPrices(models.Model):
    _name = 'club.event_prices'
    _description = "Cours Prix"

    name = fields.Char("Nom de l'option", compute='_compute_name')
    sequence = fields.Integer(string='Séquence')
    training_days = fields.Integer('Nombres entrainements', default=1)
    training_name = fields.Char("Nom de l'option")
    price = fields.Integer('Prix inscription')
    is_complete = fields.Boolean('Est complet', compute='_compute_registration_available')
    limit = fields.Integer('Nbr max participants', default=0)
    event_id = fields.Many2one("club.event", string="Evénement")
    currency_id = fields.Many2one(
        'res.currency', 'Currency', compute='_compute_currency_id')
    event_ids = fields.Many2many(
        comodel_name="club.inscription",  # Changé de club.inscriptions à club.inscription
        relation="event_price_rel",
        column1="price_id",
        column2="event_id",
        string="Inscriptions liés"
    )

    def _compute_registration_available(self):
        for line in self:
            line.is_complete = False
            if line.event_ids:
                confirmed_count = len(line.event_ids.filtered(lambda r: r.state == 'confirm'))
                line.is_complete = line.limit > 0 and confirmed_count >= line.limit


    def _compute_currency_id(self):
        main_company = self.env['res.company']._get_main_company()
        for template in self:
            template.currency_id = main_company.currency_id.id

    def _compute_name(self):
        for training in self:
            if training.training_name:
                training.name = training.training_name
            else:
                training.name = training.training_days + ' entrainement(s) ' + str(training.price) + '€'

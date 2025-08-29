# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.
import logging
_logger = logging.getLogger(__name__)

from odoo import api, fields, models, _
from dateutil.relativedelta import relativedelta
from datetime import date, datetime

import datetime

try:
    import base64
except ImportError:
    _logger.debug('Cannot `import base64`.')


class EventRegistration(models.Model):
    _inherit = 'event.registration'

    club_member_id = fields.Many2one('club.member', string='Membre')
    selection_type_registration = fields.Selection([('nouveau', 'Nouveau'),
                                        ('inscrit', 'Inscrit')], string="Type d'inscription")
    selected_inscription = fields.Many2one('club.member', string='Membre')

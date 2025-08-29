# -*- coding: utf-8 -*-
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


class ResPartner(models.Model):
    _inherit = 'res.partner'

    type = fields.Selection(selection_add=[('member', 'Membre')])
    club_member_id = fields.One2many('club.member', 'partner_id', string='Membre')

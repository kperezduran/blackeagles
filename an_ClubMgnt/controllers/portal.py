# -*- coding: utf-8 -*-

import binascii

from odoo import fields, http, _
from odoo.exceptions import AccessError, MissingError, ValidationError
from odoo.fields import Command
from odoo.http import request

from odoo.addons.payment import utils as payment_utils
from odoo.addons.payment.controllers import portal as payment_portal
from odoo.addons.portal.controllers.mail import _message_post_helper
from odoo.addons.portal.controllers.portal import pager as portal_pager


class CustomerPortal(payment_portal.PaymentPortal):

    def _prepare_home_portal_values(self, counters):
        values = super()._prepare_home_portal_values(counters)
        partner = request.env.user.partner_id

        ClubMember = request.env['club.member']
        if 'member_count' in counters:
            values['member_count'] = ClubMember.search_count(self._prepare_members_domain(partner)) \
                if ClubMember.check_access_rights('read', raise_exception=False) else 0

        return values

    def _prepare_members_domain(self, partner):
        return [
            ('partner_id', '=', [partner.id])
        ]


    def _get_member_searchbar_sortings(self):
        return {
            'name': {'label': _('Nom/prénom'), 'order': 'name'},
        }

    def _prepare_member_portal_rendering_values(
        self, page=1, sortby=None, **kwargs
    ):
        ClubMember = request.env['club.member']

        if not sortby:
            sortby = 'name'

        partner = request.env.user.partner_id
        values = self._prepare_portal_layout_values()

        url = "/my/members"
        domain = self._prepare_members_domain(partner)

        searchbar_sortings = self._get_member_searchbar_sortings()

        sort_order = searchbar_sortings[sortby]['order']

        pager_values = portal_pager(
            url=url,
            total=ClubMember.search_count(domain),
            page=page,
            step=self._items_per_page,
            url_args={'sortby': sortby},
        )
        members = ClubMember.search(domain, order=sort_order, limit=self._items_per_page, offset=pager_values['offset'])

        values.update({
            'members': members.sudo() if members else ClubMember,
            'page_name': 'member',
            'pager': pager_values,
            'default_url': url,
            'searchbar_sortings': searchbar_sortings,
            'sortby': sortby,
        })

        return values


    @http.route(['/my/members', '/my/members/page/<int:page>'], type='http', auth="public", website=True)
    def portal_my_members(self, **kwargs):
        values = self._prepare_member_portal_rendering_values(quotation_page=False, **kwargs)
        request.session['my_members_history'] = values['members'].ids[:100]
        return request.render("an_ClubMgnt.portal_my_members", values)

    @http.route(['/my/members/<int:member_id>'], type='http', auth="public", website=True)
    def portal_member_page(
        self,
        member_id,
        access_token=None,
        message=False,
        downpayment=None,
        **kw
    ):
        try:
            member_sudo = self._document_check_access('club.member', member_id, access_token=access_token)
        except (AccessError, MissingError):
            return request.redirect('/my')

        backend_url = f'/web#model={member_sudo._name}'\
                      f'&id={member_sudo.id}'\
                      f'&action={member_sudo._get_portal_return_action().id}'\
                      f'&view_type=form'
        values = {
            'member': member_sudo,
            'message': message,
            'report_type': 'html',
            'backend_url': backend_url,
            'res_company': member_sudo.sudo().partner_id.company_id,  # Used to display correct company logo
        }

        history_session_key = 'my_members_history'

        values = self._get_page_view_values(
            member_sudo, access_token, values, history_session_key, False)

        return request.render('an_ClubMgnt.member_portal_template', values)


    @http.route(['/my/member_update/<int:member_id>'], type='http', auth="public", website=True)
    def memberUpdate(self, member_id=None, redirect=None, **post):
        values = {}
        Member = request.env['club.member']
        member = Member.sudo().browse(int(member_id))

        if post and request.httprequest.method == 'POST':
            values.update(post)
            # raise AccessError(values)
            member.sudo().write(values)

        values.update({
            'member': member,
        })
        return request.render("an_ClubMgnt.member_portal_template", values)

    @http.route(['/my/member_delete/<int:member_id>'], csrf=False, type='json', auth="public", website=True)
    def memberDelete(self, member_id=None, redirect=None, **post):
        values = {}
        Member = request.env['club.member']
        member = Member.sudo().browse(int(member_id))
        try:
            member.sudo().write({
                'active': False
            })

            return True
        except (AccessError, MissingError):
            return False

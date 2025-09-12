# -*- coding: utf-8 -*-
import logging
from pydoc import render_doc

from odoo import fields, http, SUPERUSER_ID, tools, _
from collections import defaultdict
from odoo.http import request, route
from odoo.exceptions import AccessError, MissingError, ValidationError,UserError
from odoo.addons.website.controllers import main

_logger = logging.getLogger(__name__)


class ClubPages(main.Website):
    @http.route(['/club_event', '/club_event/<int:event_id>'], type='http', auth="public", website=True, index=True)
    def ClubEventPage(self, event_id=None, **post):
        Events = request.env['club.event']
        if event_id:
            event = Events.search([('id', '=', event_id)], order='website_sequence asc')

            values = {
                'event': event,
                'main_object': event,
            }
            return request.render("an_ClubMgnt.club_event_page", values)

        else:
            events = Events.search([], order='website_sequence asc')
            values = {
                'events': events
            }
            return request.render("an_ClubMgnt.club_events_page", values)

    @http.route(['/club_event/<int:event_id>/register'], type='http', auth="user", website=True, index=True)
    def ClubEventRegister(self, event_id=None, **post):
        Events = request.env['club.event']
        if event_id:
            event = Events.search([('id', '=', event_id)], order='website_sequence asc')

            values = {
                'event': event,
            }
            return request.render("an_ClubMgnt.club_register_event_page", values)

        else:
            return False

    @http.route(['/club_event/<int:event_id>/do_register'], type='json', auth="public", website=True, index=True)
    def ClubEventDoRegister(self, event_id=None, **post):
        Events = request.env['club.event']
        if event_id:
            event = Events.search([('id', '=', event_id),('is_published', '=', True)], order='website_sequence asc')

            values = {
                'event': event,
            }
            return request.render("an_ClubMgnt.club_register_event_page", values)

        else:
            return request.redirect('/')

    def create_registration(self, event, member, category_id, calendars):
        Registration = request.env['club.inscription']

        inscription = Registration.create({
            'name': member.member_name + ' ' + member.member_surname,
            'state': 'draft',
            'date': fields.Date.today(),
            'member_id': member.id,
            'event_id': event.id,
            'category_id': int(category_id),
        })
        if inscription:
            inscription.write({
            'category_calendar_ids': [(6, 0, calendars)]
            })
            return inscription
        else:
            return None

    def create_registration_stage(self, event, member, options):
        Registration = request.env['club.inscription']

        inscription = Registration.create({
            'name': member.member_name + ' ' + member.member_surname,
            'state': 'draft',
            'date': fields.Date.today(),
            'member_id': member.id,
            'event_id': event.id,
        })
        if inscription:
            inscription.write({
            'selected_option': [(6, 0, options)]
            })

            return inscription
        else:
            return None


    @http.route(['/club/register_create/<int:event_id>'], type='http', auth="public", website=True)
    def register_memberToEvent(self, event_id=None, redirection=None, **post):
        Events = request.env['club.event']
        Member = request.env['club.member']
        event = Events.browse(event_id)
        # calendar_ids = post.getlist('calendar_ids')
        calendars = []
        # Iterate through the post data to find keys that start with 'calendar'
        for key, value in post.items():
            if key.startswith('calendar') and value != '':
                calendars.append(int(value))
        options = []
        for key, value in post.items():
            if key.startswith('option') and value != '':
                options.append(int(value))
        member_name = post.get('member_name')
        member_surname = post.get('member_surname')
        email = post.get('email')
        mobile = post.get('mobile')
        birthday = post.get('birthday')
        national_register = post.get('national_register')
        actual_club = post.get('actual_club')
        taille = post.get('taille')
        position_player = post.get('position_player')
        pointure = post.get('pointure')
        allergies = post.get('allergies')
        gdpr = post.get('gdpr')
        image_rights = post.get('image_rights')
        category_id = post.get('category_id')
        partner_id = request.env.user.sudo().partner_id.id
        member_exist = Member.search([('member_surname', '=', member_surname),('member_name', '=', member_name),('birthday', '=', birthday),('partner_id', '=', partner_id)])
        if member_exist:
            raise UserError('Un membre est déjà enregistré sur votre compte avec les mêmes nom, prénom et date de naissance')

        else:
            member = Member.create({
                'member_name': member_name,
                'member_surname': member_surname,
                'email': email,
                'mobile': mobile,
                'birthday': birthday,
                'national_register': national_register,
                'actual_club': actual_club,
                'taille': taille,
                'position_player': position_player,
                'pointure': pointure,
                'allergies': allergies,
                'gdpr': gdpr,
                'image_rights': image_rights,
                'partner_id': partner_id,
            })
            inscription = None
            if event.type in ('stage', 'tournament'):
                inscription = self.create_registration_stage(event=event, member=member, options=options)
            else:
                inscription = self.create_registration(event=event, member=member, category_id=category_id, calendars=calendars)

            reload = post.get('reload')
            if reload:
                return request.redirect(f'/club_event/{event_id}/register')
            elif event.product_ids:
                # Redirect to variant selection page instead of product page
                return request.redirect(f'/club/select_variants/{inscription.id}/{event.product_ids[0].id}')
            else:
                return request.redirect('/shop/cart')

    @http.route(['/club/get_price_register/<int:event_id>'], type='json', auth="public", website=True)
    def get_price_inscription(self, event_id=None, nbr_calendar=0):
        Events = request.env['club.event']
        event = Events.browse(event_id)
        if nbr_calendar > 0:
            price = event.payment_ids.filtered(lambda e: e.training_days == nbr_calendar).price
            return price
        else:
            return 0

    @http.route(['/shop/get_combination_info'], type='json', auth="public", website=True)
    def get_combination_info(self, product_template_id, combination=None, product_id=False, add_qty=1, **kw):
        """
        Accepts `combination` as:
          - [value_id, ...]  (product.attribute.value ids)
          - {attribute_id: value_id, ...}
          - [{'attribute_id': X, 'value_id': Y}, ...]
        Resolves them to product.template.attribute.value records (PTAV) for the template,
        then calls _get_combination_info(combination=ptav_ids, ...).
        """
        try:
            pt = request.env['product.template'].browse(int(product_template_id))
            if not pt.exists():
                return {}

            # 1) Normalize the incoming combination into a list of product.attribute.value IDs
            pav_ids = []
            if combination:
                combination_temp = {}
                combination_temp['27'] = combination[0]  # Ensure uniqueness
                combination_temp['30'] = combination[1]  # Ensure uniqueness
                combination = combination_temp
                # case: dict {attribute_id: value_id}
                if isinstance(combination, dict):
                    pav_ids = [int(v) for v in combination.values() if v]
                # case: list
                elif isinstance(combination, list):
                    if combination and isinstance(combination[0], dict):
                        # list of {attribute_id, value_id}
                        for item in combination:
                            v = item.get('value_id')
                            if v:
                                pav_ids.append(int(v))
                        # (attribute_id is not needed server-side once we have value_id)
                    else:
                        # list of value_ids
                        pav_ids = [int(v) for v in combination if v]
                else:
                    # single scalar?
                    try:
                        pav_ids = [int(combination)]
                    except Exception:
                        pav_ids = []

            # 2) Map product.attribute.value -> product.template.attribute.value for THIS template
            ptav_model = request.env['product.template.attribute.value']
            ptav_ids = ptav_model.search([
                ('product_tmpl_id', '=', pt.id),
                ('product_attribute_value_id', 'in', list(pav_ids) or [])
            ]).ids

            # 3) Build kwargs for _get_combination_info
            #    In Odoo 17, the method expects 'combination' as PTAV recordset (or ids) and optional product_id
            ctx = dict(request.context, website_sale_stock_get_quantity=True)

            # If caller already knows a product_id, pass it along; otherwise let combo decide the variant.
            res = pt.with_context(ctx)._get_combination_info(
                combination=ptav_model.browse(ptav_ids),
                product_id=int(product_id) if product_id else False,
                add_qty=int(add_qty) if add_qty else 1,
                **kw
            )

            # 4) Ensure product_id appears when a valid variant is determined
            # (Odoo normally includes it, but we keep a small safety net)
            if res and not res.get('product_id'):
                variant = pt._get_variant_from_attribute_values(ptav_model.browse(ptav_ids))
                if variant:
                    res['product_id'] = variant.id

            return res or {}
        except Exception as e:
            _logger.exception("Error in get_combination_info: %s", e)
            return {
                'product_id': False,
                'product_name': 'Error',
                'price': 0,
                'list_price': 0,
                'has_discounted_price': False,
                'is_combination_possible': False,
                'error_message': str(e),
            }


    @http.route(['/club/register_member/<int:member_id>/<int:event_id>'], type='http', auth="public", website=True)
    def register_newMemberToEvent(self, event_id=None, member_id=None, redirection=None, **post):
        Events = request.env['club.event']
        Member = request.env['club.member']
        event = Events.browse(event_id)
        calendars = []
        for key, value in post.items():
            if key.startswith('calendar') and value != '':
                calendars.append(int(value))
        options = []
        for key, value in post.items():
            if key.startswith('option') and value != '':
                options.append(int(value))
        member_name = post.get('member_name')
        member_surname = post.get('member_surname')
        email = post.get('email')
        mobile = post.get('mobile')
        birthday = post.get('birthday')
        national_register = post.get('national_register')
        actual_club = post.get('actual_club')
        taille = post.get('taille')
        position_player = post.get('position_player')
        pointure = post.get('pointure')
        allergies = post.get('allergies')
        gdpr = post.get('gdpr')
        image_rights = post.get('image_rights')
        category_id = post.get('category_id')
        member_exist = Member.browse(member_id)
        if member_exist:

            member_exist.write({
                'member_name': member_name,
                'member_surname': member_surname,
                'email': email,
                'mobile': mobile,
                'birthday': birthday,
                'national_register': national_register,
                'actual_club': actual_club,
                'taille': taille,
                'position_player': position_player,
                'pointure': pointure,
                'allergies': allergies,
                'gdpr': gdpr,
                'image_rights': image_rights,
            })
            inscription = None
            if event.type in ('stage', 'tournament'):
                inscription = self.create_registration_stage(event=event, member=member_exist, options=options)
            else:
                inscription = self.create_registration(event=event, member=member_exist, category_id=category_id, calendars=calendars)

            reload = post.get('reload')
            if reload:

                line = self._create_orderLine(inscription)
                inscription.sudo().write({
                    'sale_order_line_id': line.id if line else None
                })
                return request.redirect(f'/club_event/{event_id}/register')
            elif event.product_ids:
                # Redirect to variant selection page instead of product page
                return request.redirect(f'/club/select_variants/{inscription.id}/{event.product_ids[0].id}')
            else:

                line = self._create_orderLine(inscription)
                inscription.sudo().write({
                    'sale_order_line_id': line.id if line else None
                })
                return request.redirect('/shop/cart')
        else:
            raise UserError("une erreur s'est produite. veuillez contact le gestionnaire")

    @http.route(['/get_member_info/<int:member_id>/<int:event_id>'], type='json', auth="public", website=True)
    def get_memberInfo(self, member_id=None, event_id=None, **kwargs):
        Member = request.env['club.member'].sudo().browse(member_id)
        is_subscribed = Member.is_subscribed(event_id)
        if not Member.exists():
            return {'error': 'Member not found'}
        member_data = Member.read(
            ['id', 'member_name', 'member_surname', 'email', 'mobile', 'phone', 'birthday', 'birthplace', 'street',
             'street_number', 'street2', 'zipcode', 'city', 'pays', 'national_register', 'type_mutuel', 'license',
             'assurance', 'position_player', 'allergies', 'pointure', 'taille', 'gdpr', 'image_rights', 'actual_club'])[0]
        response_data = {
            'member': {
                'id': member_data['id'],
                'member_name': member_data['member_name'],
                'member_surname': member_data['member_surname'],
                'email': member_data['email'],
                'mobile': member_data['mobile'],
                'phone': member_data['phone'],
                'birthday': member_data['birthday'],
                'birthplace': member_data['birthplace'],
                'street': member_data['street'],
                'street_number': member_data['street_number'],
                'street2': member_data['street2'],
                'zipcode': member_data['zipcode'],
                'city': member_data['city'],
                'pays': member_data['pays'],
                'national_register': member_data['national_register'],
                'type_mutuel': member_data['type_mutuel'],
                'license': member_data['license'],
                'assurance': member_data['assurance'],
                'position_player': member_data['position_player'],
                'actual_club': member_data['actual_club'],
                'allergies': member_data['allergies'],
                'pointure': member_data['pointure'],
                'taille': member_data['taille'],
                'gdpr': member_data['gdpr'],
                'image_rights': member_data['image_rights'],
                'is_subscribed': is_subscribed
            }
        }

        # Return the response data in the requested format
        return response_data

    @http.route(['/club/select_variants/<int:inscription_id>/<int:product_id>'], type='http', auth="public", website=True)
    def select_product_variants(self, inscription_id=None, product_id=None, **post):
        """
        Display a page for selecting product variants and add to cart
        """
        Inscription = request.env['club.inscription']
        Product = request.env['product.template']
        
        inscription = Inscription.browse(inscription_id)
        product = Product.browse(product_id)
        
        if not inscription.exists() or not product.exists():
            return request.redirect('/shop/cart')
            
        # If form is submitted
        if post.get('add_to_cart'):
            # Get selected variant
            product_variant_id = post.get('product_variant_id')
            if product_variant_id:
                # Add product to cart

                # Update member's taille and pointure fields if they match attribute values
                member = inscription.member_id

                line = self._create_orderLine(inscription)
                inscription.sudo().write({
                    'sale_order_line_id': line.id if line else None
                })
                # Get the selected attribute values
                for key, value in post.items():
                    if key.startswith('attribute_') and value:
                        attr_value = request.env['product.attribute.value'].browse(int(value))
                        attr_name = attr_value.attribute_id.name.lower()

                        # If attribute is related to taille (size)
                        if 'taille' in attr_name or 'size' in attr_name:
                            # Try to find a matching value in the taille selection field
                            taille_values = dict(member._fields['taille'].selection)
                            for t_value in taille_values:
                                if attr_value.name.lower() in taille_values[t_value].lower() or t_value.lower() in attr_value.name.lower():
                                    member.write({'taille': t_value})
                                    break

                        # If attribute is related to pointure (shoe size)
                        if 'pointure' in attr_name or 'shoe' in attr_name or 'point' in attr_name:
                            # Try to find a matching value in the pointure selection field
                            pointure_values = dict(member._fields['pointure'].selection)
                            for p_value in pointure_values:
                                if attr_value.name.lower() in pointure_values[p_value].lower() or p_value.lower() in attr_value.name.lower():
                                    member.write({'pointure': p_value})
                                    break

                product_variant = request.env['product.product'].browse(int(product_variant_id))
                result = request.website.sale_get_order(force_create=True)._cart_update(
                    product_id=int(product_variant_id),
                    add_qty=1
                )
                inscription = Inscription.browse(inscription_id)

                sale_line = request.env['sale.order.line'].sudo().browse(result.get('line_id', False))
                inscription.sudo().write({'psale_order_line_id': sale_line.id})
                if sale_line:
                    sale_line.sudo().write({
                        'is_pack': True,  # Mark this line as an inscription
                    })
                # Create order line for the inscription
                # self._create_orderLine(inscription)
                if post.get('redo_register') == 'true':
                    return request.redirect(f'/club_event/{inscription.event_id.id}/register')
                else:
                    return request.redirect('/shop/cart')
        
        values = {
            'inscription': inscription,
            'product': product,
            'redirection': f'/club_event/{inscription.event_id.id}/register'
        }
        return request.render("an_ClubMgnt.club_select_variants", values)

    def _create_orderLine(self, inscription=None):
        if inscription:
            order_line_model = request.env['sale.order.line']
            product_model = request.env['product.product']
            order = request.website.sale_get_order(force_create=True)
            if order.state != 'draft':
                request.website.sale_reset()
                order = request.website.sale_get_order(force_create=True)
            iterator = 0

            last_line = order_line_model.search([('order_id', '=', order.id), ('is_delivery', '=', False)],
                                                limit=1, order="sequence desc")
            if last_line:
                iterator = last_line.sequence

            reservation_product = product_model.browse(323)

            if inscription.event_id.type in ('annual_child', 'annual_adult', 'after'):
                reservation_name = ('Inscription pour: ' + inscription.name +
                                    '\n' + inscription.event_id.name +
                                    '\n' + str(inscription.category_calendar_ids.mapped('name')).replace('[', '').replace(']', '').replace('\'', ''))
            elif inscription.event_id.type in ('stage', 'tournament'):
                reservation_name = ('Inscription pour: ' + inscription.name +
                                    '\n' + inscription.event_id.name +
                                    '\n' + str(inscription.selected_option.mapped('training_name')).replace('[', '').replace(']', '').replace('\'', ''))
            elif inscription.event_id.type not in ('stage', 'tournament','annual_child', 'annual_adult', 'after'):

                reservation_name = ('Inscription pour: ' + inscription.name +
                                    '\n' + inscription.event_id.name +
                                    '\n' + str(inscription.category_calendar_ids.mapped('name')).replace('[', '').replace(']', '').replace('\'', ''))

            if inscription.event_id.type in ('annual_child', 'annual_adult', 'after'):
                reservation_price = inscription.event_id.payment_ids.filtered(lambda e: e.training_days == len(inscription.category_calendar_ids)).price
            elif inscription.event_id.type in ('stage', 'tournament'):
                reservation_price = 0
                reservation_price += sum(option.price for option in inscription.selected_option)
            else:
                reservation_price = 0
            # Check if this is a promotional line or an inscription-related line
            is_promo = False
            if 'code promotion' in reservation_name.lower():
                is_promo = True
            
            # Set is_promotion to True for all inscription-related lines to make them non-editable
            # This includes both promotional lines and regular inscription lines
            line = order_line_model.sudo().create({
                'sequence': iterator,  # Link to the selected sale order
                'order_id': order.id,  # Link to the selected sale order
                'product_id': reservation_product.id,
                'name': reservation_name,  # Use the product name
                'product_uom_qty': 1,  # Use quantity from the file (or default 1)
                'price_unit': reservation_price,  # Default price, could be modified
                'product_uom': reservation_product.uom_id.id,  # Set the UoM for the product
                'is_promotion': True,  # Mark all inscription lines as non-editable
            })

            return line
        else:
            return False

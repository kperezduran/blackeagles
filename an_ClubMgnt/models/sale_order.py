from odoo import api, fields, models, _
from odoo.exceptions import UserError
import logging

_logger = logging.getLogger(__name__)


class SaleOrder(models.Model):
    _inherit = "sale.order"

    def has_inscription(self):
        for order in self:
            for line in order.order_line:
                if line.inscription_ids:
                    return True
            return False

    def has_mollie_payment_only(self):
        for order in self:
            for line in order.order_line:
                if line.inscription_ids:
                    for inscription in line.inscription_ids:
                        if inscription.event_id.mollie_obligatoire:
                            return True
        return False

    def _create_invoices(self, grouped=False, final=False, date=None):
        for order in self:
            for line in order.order_line:
                if line.inscription_ids:
                    for inscription in line.inscription_ids:
                        if inscription.event_id.is_anderlecht == True:
                            order.sudo().write({
                                    'company_id': 2,
                                    'warehouse_id': 2,
                                })
        invoices = super()._create_invoices(grouped, final, date)
        return invoices

    def _cart_find_product_line(self, product_id=None, line_id=None, inscription_ids=False, **kwargs):
        lines = super()._cart_find_product_line(product_id, line_id, **kwargs)
        if line_id or not inscription_ids:
            return lines
        return lines.filtered(lambda line: line.event_ticket_id.id == inscription_ids)

    def _verify_updated_quantity(self, order_line, product_id, new_qty, inscription_ids=False, **kwargs):
        new_qty, warning = super()._verify_updated_quantity(order_line, product_id, new_qty, **kwargs)

        if not inscription_ids:
            if not order_line.event_ticket_id or new_qty < order_line.product_uom_qty:
                return new_qty, warning
            return order_line.product_uom_qty, _("You cannot raise manually the event ticket quantity in your cart")

        ticket = self.env['club.inscriptions'].with_context(prefetch_fields=False).browse(inscription_ids).exists()
        if not ticket:
            _logger.warning("Attempt to add non-existent inscription: %s", inscription_ids)
            raise UserError(_("The provided inscription doesn't exist or is invalid."))

        existing_qty = order_line.product_uom_qty if order_line else 0
        qty_added = new_qty - existing_qty
        warning = ''

        return new_qty, warning

    def _prepare_order_line_values(self, product_id, quantity, inscription_ids=False, **kwargs):
        values = super()._prepare_order_line_values(product_id, quantity, **kwargs)

        if not inscription_ids:
            return values

        inscription = self.env['club.inscription'].browse(inscription_ids)
        if not inscription.exists():
            _logger.error("Invalid inscription ID: %s", inscription_ids)
            raise UserError(_("The inscription you are trying to add does not exist."))

        if inscription.product_id.id != product_id:
            _logger.error("Product mismatch for inscription ID %s: Expected %s, got %s",
                          inscription_ids, inscription.product_id.id, product_id)
            raise UserError(_("The selected product does not match the inscription product."))

        values.update({
            'event_id': inscription.event_id.id,
            'inscription_id': inscription.id
        })

        return values

    def _update_cart_line_values(self, order_line, update_values):
        old_qty = order_line.product_uom_qty
        super()._update_cart_line_values(order_line, update_values)

        if not order_line.inscription_ids:
            return

        new_qty = order_line.product_uom_qty
        if new_qty < old_qty:
            inscriptions = self.env['club.inscription'].filtered(lambda i:
                                                                 i.state != 'cancel' and
                                                                 i.sale_order_id == self and
                                                                 i.event_ticket_id == order_line.event_ticket_id
                                                                 )[:old_qty - new_qty]
            inscriptions.action_cancel()

    def _recompute_prices(self):
        lines_to_recompute = self._get_update_prices_lines().filtered(lambda line: line.inscription_ids == None)
        lines_to_recompute.invalidate_recordset(['pricelist_item_id'])
        lines_to_recompute._compute_price_unit()
        # Special case: we want to overwrite the existing discount on _recompute_prices call
        # i.e. to make sure the discount is correctly reset
        # if pricelist discount_policy is different than when the price was first computed.
        lines_to_recompute.discount = 0.0
        lines_to_recompute._compute_discount()
        self.show_update_pricelist = False

    def action_confirm(self):
        # Confirm the sale order
        result = super(SaleOrder, self).action_confirm()

        # Get linked club inscriptions through sale order lines
        inscriptions = self.env['club.inscription'].search([
            ('sale_order_line_id.order_id', '=', self.id),
            ('state', '=', 'draft')  # Target only draft inscriptions
        ])

        if not inscriptions:
            return result

        # Process each linked club.inscription
        for inscription in inscriptions:
            # Confirm the registration
            inscription.write({'state': 'confirm'})

            # Generate and attach assurance document
            # attachment = inscription.generate_and_attach_assurance_document()
            #
            # # Send email with the attachment
            # template = self.env.ref('an_ClubMgnt.email_template_membre_reminder')
            # template.attachment_ids = [(6,0, [attachment.id])]
            # template.send_mail(inscription.id, force_send=True)

        return result

class SaleOrderLine(models.Model):
    _inherit = "sale.order.line"

    def unlink(self):
        """Override unlink method to handle inscriptions properly and avoid recursive deletion."""
        # Store inscriptions to delete after the sale_order_line is deleted
        inscriptions_to_delete = []
        lines_without_inscriptions = []
        
        for sale_line in self:
            if sale_line.inscription_ids:
                # Store inscriptions for later deletion to avoid recursion
                inscriptions_to_delete.extend(sale_line.inscription_ids.ids)
            else:
                # If no inscriptions, we can safely delete this line normally
                lines_without_inscriptions.append(sale_line.id)
        
        # First delete lines without inscriptions using standard method
        result = False
        if lines_without_inscriptions:
            result = super(SaleOrderLine, self.browse(lines_without_inscriptions)).unlink()
        
        # For lines with inscriptions, we need to:
        # 1. Detach the inscriptions from the sale_order_line to break the link
        # 2. Delete the sale_order_line directly with SQL to avoid triggering the override
        # 3. Delete the detached inscriptions
        
        if inscriptions_to_delete:
            # Get the inscriptions
            inscriptions = self.env['club.inscription'].browse(inscriptions_to_delete)
            
            # Detach inscriptions from sale_order_line to break the link
            inscriptions.write({'sale_order_line_id': False})
            
            # Delete the sale_order_lines directly with SQL
            self.env.cr.execute(
                "DELETE FROM sale_order_line WHERE id IN %s AND id NOT IN %s",
                (tuple(self.ids), tuple(lines_without_inscriptions) if lines_without_inscriptions else (0,))
            )
            # Delete the sale_order_lines directly with SQL
            for inscription in inscriptions:
                line_id = inscription.psale_order_line_id.id
                if line_id:
                    self.env.cr.execute(
                        "DELETE FROM sale_order_line WHERE id = %s",
                        (line_id,),
                    )
            
            # Now delete the detached inscriptions
            inscriptions.unlink()
        
        return result or True

    inscription_ids = fields.One2many('club.inscription', 'sale_order_line_id', string="Club Inscriptions")
    is_promotion = fields.Boolean(string="Is Promotion", default=False,
                                 help="Indicates if this line was added with a promotion code and should not be modified")
    is_pack = fields.Boolean(string="Is Promotion", default=False)

    @api.depends('product_id.display_name', 'event_ticket_id.display_name', 'inscription_ids')
    def _compute_name_short(self):
        """ If the sale order line concerns a ticket, we don't want the product name, but the ticket name instead.
        """
        super(SaleOrderLine, self)._compute_name_short()

        for record in self:
            reservation_name = record.product_id.display_name
            if record.product_id.detailed_type == 'club_event':
                if record.inscription_ids:
                    for inscription in record.inscription_ids:
                        if inscription.event_id.type in ('annual_child', 'annual_adult', 'after'):
                            reservation_name = ('Inscription pour: ' + inscription.name +
                                                '\n' + inscription.event_id.name +
                                                '\n' + str(inscription.category_calendar_ids.mapped('name')).replace('[', '').replace(']', '').replace('\'', ''))
                        elif inscription.event_id.type in ('stage', 'tournament'):
                            reservation_name = ('Inscription pour: ' + inscription.name +
                                                '\n' + inscription.event_id.name +
                                                '\n' + str(inscription.selected_option.mapped('training_name')).replace('[', '').replace(']', '').replace('\'', ''))

                    record.name_short = reservation_name
                else:

                    record.name_short = record.inscription_ids.mapped('name')
            else:
                super(SaleOrderLine, self)._compute_name_short()

class ProductTemplate(models.Model):
    _inherit = 'product.template'

    detailed_type = fields.Selection(selection_add=[
        ('club_event', 'Event Product'),
    ], ondelete={'club_event': 'set service'})

    @api.onchange('detailed_type')
    def _onchange_type_event(self):
        if self.detailed_type == 'club_event':
            self.invoice_policy = 'order'

    def _detailed_type_mapping(self):
        type_mapping = super()._detailed_type_mapping()
        type_mapping['club_event'] = 'service'
        return type_mapping


class Product(models.Model):
    _inherit = 'product.product'

    event_ids = fields.One2many('club.event', 'product_id', string='Event Produit')
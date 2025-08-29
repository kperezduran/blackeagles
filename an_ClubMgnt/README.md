# BlackEagles Club Management Module

## Event Registration with Product Variant Selection

### Overview

This extension enhances the event registration process by automatically adding products to the cart with variant selection, instead of redirecting to the product page. When a user registers for an event that has associated products, they are now presented with a variant selection page where they can choose product attributes (like size, color, etc.). The selected variant is then automatically added to the cart, and the member's profile is updated with the selected attribute values.

### Key Features

1. **Automatic Product Variant Selection**: Instead of redirecting to the product page, users are shown a dedicated variant selection page.
2. **Member Profile Update**: The selected attribute values for "Taille" (size) and "Pointure" (shoe size) are automatically saved to the member's profile.
3. **Seamless Cart Integration**: The selected product variant is automatically added to the cart after selection.

### Technical Implementation

#### Controller Methods

1. **register_memberToEvent** and **register_newMemberToEvent**: Modified to redirect to the variant selection page instead of the product page.
2. **select_product_variants**: New controller method that handles the variant selection process.

```python
@http.route(['/club/select_variants/<int:inscription_id>/<int:product_id>'], type='http', auth="public", website=True)
def select_product_variants(self, inscription_id=None, product_id=None, **post):
    """
    Display a page for selecting product variants and add to cart
    """
    # Implementation details...
```

#### Templates

1. **club_select_variants**: Main template for the variant selection page.
2. **club_variant_assets**: JavaScript assets for handling dynamic variant selection.

#### JavaScript

The JavaScript code (in `variant_equipement.js`) handles the dynamic variant selection process:
- Uses modern ES6 import syntax compatible with Odoo 17
- Listens for changes to the variant selection dropdowns
- Updates the hidden input with the selected variant ID
- Uses Odoo's RPC to get the correct product variant ID based on the selected attribute values

```javascript
/** @odoo-module **/

import publicWidget from 'web.public.widget';

publicWidget.registry.ClubVariantSelection = publicWidget.Widget.extend({
    selector: '.js_add_cart_variants',
    events: {
        'change .js_variant_change': '_onChangeVariant',
    },
    
    // Implementation details...
});

export default publicWidget.registry.ClubVariantSelection;
```

### Usage

1. User fills out the event registration form
2. User submits the form
3. If the event has associated products, the user is redirected to the variant selection page
4. User selects product variants
5. User clicks "Add to Cart"
6. The product is added to the cart and the member's profile is updated
7. User is redirected to the cart page

### Attribute Mapping

The extension automatically maps product attribute values to member fields:
- Attributes containing "taille" or "size" in their name are mapped to the member's `taille` field
- Attributes containing "pointure", "shoe", or "point" in their name are mapped to the member's `pointure` field

This mapping is done by comparing the attribute value names with the selection field values in the member model.

## Inscription and Cart Management

### Overview

This extension enhances the cart management for event registrations by:

1. **Protecting Promotional Product Lines**: Product lines added with promotion codes are protected from modification or deletion.
2. **Automatic Cart Cleanup**: When an inscription (registration) is deleted, the associated product is automatically removed from the cart, unless it's a promotional product.

### Technical Implementation

#### Protection for Promotional Product Lines

1. Added a boolean field `is_promotion` to the `sale.order.line` model to identify lines added with promotion codes.
2. Modified the `_create_orderLine` method to set this field for inscription-related lines by checking if the reservation name contains "code promotion".

```python
# Check if this is a promotional line
is_promo = False
if 'code promotion' in reservation_name.lower():
    is_promo = True
    
line = order_line_model.sudo().create({
    # ... other fields ...
    'is_promotion': is_promo,  # Mark as promotional line if applicable
})
```

#### Automatic Product Removal

1. Overrode the `unlink` method in the `club.inscription` model to remove related order lines when an inscription is deleted, but only if they're not promotional lines.

```python
def unlink(self):
    """Override unlink method to remove related order lines when inscription is deleted,
    but only if they're not promotional lines."""
    for inscription in self:
        # Check if there's a related order line
        if inscription.sale_order_line_id:
            # Only delete the order line if it's not a promotional line
            if not inscription.sale_order_line_id.is_promotion:
                # Remove the order line from the cart
                inscription.sale_order_line_id.unlink()
    # Call the standard unlink method
    return super(ClubInscription, self).unlink()
```

### Usage

This functionality works automatically in the background:

1. When a product is added to the cart with a promotion code, it is marked as a promotional line.
2. When an inscription is deleted, the associated product is automatically removed from the cart, unless it's a promotional product.

This ensures that promotional product lines are preserved even when the associated inscription is deleted, while regular product lines are removed to keep the cart clean.
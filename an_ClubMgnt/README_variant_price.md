# Adding Price Display to Variant Selection

This document describes the changes made to add price display to the product variant selection template in the BlackEagles Club Management module.

## Overview

The product variant selection template now displays the price of the selected variant and updates it dynamically when a different variant is selected. If the product has a discounted price, both the original price and the discount percentage are displayed.

## Changes Made

### 1. Template Changes (`club_variant_templates.xml`)

Added a price display section to the variant selection template:

```xml
<!-- Price display section -->
<div class="mt-3 mb-3">
    <div class="d-flex justify-content-between align-items-center">
        <span class="h5 mb-0">Price:</span>
        <span class="h4 mb-0 text-primary js_variant_price">
            <span t-esc="product.list_price" t-options="{'widget': 'monetary', 'display_currency': website.currency_id}"/>
        </span>
    </div>
    <div t-attf-class="{{product.has_discounted_price and 'd-flex' or 'd-none'}} justify-content-end">
        <span class="text-muted text-decoration-line-through me-2 js_variant_list_price">
            <span t-esc="product.list_price" t-options="{'widget': 'monetary', 'display_currency': website.currency_id}"/>
        </span>
        <span class="badge bg-danger">
            <t t-esc="((product.list_price - product.price) / product.list_price * 100) if product.list_price > 0 else 0"/>% OFF
        </span>
    </div>
</div>
```

Key features:
- The main price is displayed with the class `js_variant_price` for JavaScript to update
- The original price (for discounted products) is displayed with the class `js_variant_list_price`
- The discount section is initially shown or hidden based on whether the product has a discounted price

### 2. JavaScript Changes (`variant_equipement.js`)

Added methods to update the price display when a variant is selected:

```javascript
// Update price display when a variant is selected
if (res && res.product_id) {
    $form.find('input[name="product_id"], .js_product_variant_id')
         .val(res.product_id)
         .trigger('change');
         
    // Update price display
    this._updatePriceDisplay(res);
}

/**
 * Update the price display with the information from the variant
 * 
 * @param {Object} variantInfo - The variant information from the server
 */
_updatePriceDisplay: function(variantInfo) {
    if (!variantInfo) return;
    
    const $priceDisplay = this.$el.find('.js_variant_price');
    const $listPriceDisplay = this.$el.find('.js_variant_list_price');
    const $discountDisplay = $listPriceDisplay.siblings('.badge');
    
    // Format the price with the currency
    const formattedPrice = this._formatMonetary(variantInfo.price);
    $priceDisplay.html(formattedPrice);
    
    // Handle discount display
    if (variantInfo.has_discounted_price) {
        const formattedListPrice = this._formatMonetary(variantInfo.list_price);
        $listPriceDisplay.html(formattedListPrice);
        
        // Calculate and update discount percentage
        if (variantInfo.list_price > 0) {
            const discountPercentage = Math.round((variantInfo.list_price - variantInfo.price) / variantInfo.list_price * 100);
            $discountDisplay.html(`${discountPercentage}% OFF`);
        }
        
        // Show the discount section
        $listPriceDisplay.parent().removeClass('d-none').addClass('d-flex');
    } else {
        // Hide the discount section
        $listPriceDisplay.parent().removeClass('d-flex').addClass('d-none');
    }
}
```

Key features:
- The `_updatePriceDisplay` method updates the price display with the information from the server
- The method handles both regular and discounted prices
- The discount section is shown or hidden based on whether the product has a discounted price

## How It Works

1. When the page loads, the template displays the initial price of the product
2. When a user selects a different variant, the JavaScript code makes an RPC call to get information about the selected variant
3. The server returns information about the variant, including its price
4. The JavaScript code updates the price display with the new price information
5. If the variant has a discounted price, the original price and discount percentage are displayed

## Testing

To test these changes:
1. Navigate to a product with variants
2. Select different variants
3. Verify that the price updates correctly
4. If a variant has a discounted price, verify that both the original price and discount percentage are displayed
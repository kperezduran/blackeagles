/** @odoo-module **/

import publicWidget from '@web/legacy/js/public/public_widget';

publicWidget.registry.ClubVariantSelection = publicWidget.Widget.extend({
    selector: '.js_add_cart_variants',
    events: {
        'change .js_variant_change': '_onChangeVariant',
    },

    /**
     * @override
     */
    init() {
        this._super(...arguments);
        this.rpc = this.bindService("rpc");
        this.orm = this.bindService("orm");
    },
    start: function () {
        var self = this;
        return this._super.apply(this, arguments).then(function () {
            // Initialize variant selection
            self._updateVariantSelection();
        });
    },

    /**
     * When a variant is changed, update the hidden input with the selected variant ID
     */
    _onChangeVariant: function (ev) {
        this._updateVariantSelection();
    },

    /**
     * Update the variant selection based on the selected attribute values
     */
    _updateVariantSelection: async function () {
        const $form = this.$el.closest('form');

        // 1) Get product_template_id robustly
        const productTemplateId = parseInt(
            ($form.find('input[name="product_template_id"]').val()
            || $form.closest('.js_product').data('product_template_id')
            || $form.data('product_template_id')), 10
        );

        // 2) Build combination as an ARRAY of value IDs (ints)
        const combination = [];
        $form.find('.js_variant_change').each(function () {
            const v = parseInt($(this).val(), 10);
            if (!isNaN(v)) combination.push(v);
        });
        
        // 3) Ask the server for the matching variant
        const res = await this.rpc('/shop/get_combination_info', {
            product_template_id: productTemplateId,
            combination: combination,   // <-- array, not object
            add_qty: 1,                 // harmless default; some setups expect it
        });
        console.log('Combination:', combination);
        // 4) Put the found variant in the hidden input
        if (res && res.product_id) {
            console.log('Variant found:', res.product_id, res);
            $form.find('input[name="product_variant_id"], .js_product_variant_id')
                 .val(res.product_id)
                 .trigger('change');

            console.log('Variant found:', $form.find('input[name="product_variant_id"], .js_product_variant_id'));
            // 5) Update price display
            this._updatePriceDisplay(res);
        }
    },
    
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
    },
    
    /**
     * Format a monetary value with the currency symbol
     * 
     * @param {number} value - The monetary value to format
     * @returns {string} - The formatted monetary value
     */
    _formatMonetary: function(value) {
        // Simple formatting with 2 decimal places and currency symbol
        // In a real implementation, this would use the website's currency formatting
        return '€' + value.toFixed(2);
    },
});
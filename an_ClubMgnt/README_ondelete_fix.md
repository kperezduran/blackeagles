# Fix for Inscription Deletion Issue

## Issue Description

When a sale order line linked to `inscription_ids` is deleted, the inscriptions should be deleted, but when a sale order line linked to `psale_order_line_id` is deleted, the inscriptions should NOT be deleted.

The issue was that both fields in the `ClubInscription` model had `ondelete="cascade"`, which meant that when either type of sale order line was deleted, the related inscriptions would also be deleted.

## Solution

The solution was to change the `ondelete` behavior for the `psale_order_line_id` field from "cascade" to "set null". This ensures that:

1. When a sale order line linked to `inscription_ids` is deleted, the related inscriptions are also deleted (due to `ondelete="cascade"` on `sale_order_line_id`).
2. When a sale order line linked to `pack_inscription_ids` is deleted, the related inscriptions are NOT deleted. Instead, the `psale_order_line_id` field is set to null (due to `ondelete="set null"` on `psale_order_line_id`).

## Changes Made

In `an_ClubMgnt/models/club_registration.py`, the `psale_order_line_id` field definition was changed from:

```python
psale_order_line_id = fields.Many2one('sale.order.line', string='Ligne de commande pack', ondelete="cascade")
```

to:

```python
psale_order_line_id = fields.Many2one('sale.order.line', string='Ligne de commande pack', ondelete="set null")
```

## Technical Explanation

In Odoo, the `ondelete` parameter on a Many2one field determines what happens to the record when the related record is deleted:

- `ondelete="cascade"`: When the related record is deleted, this record is also deleted.
- `ondelete="set null"`: When the related record is deleted, this field is set to null.
- `ondelete="restrict"`: When the related record is deleted, an error is raised if this record exists.

By changing the `ondelete` behavior for `psale_order_line_id` to "set null", we ensure that inscriptions are not deleted when the related sale order line is deleted, which is the desired behavior for pack inscriptions.

## Testing

To test this fix:

1. Create a sale order with both regular inscriptions and pack inscriptions.
2. Delete the sale order line linked to regular inscriptions and verify that the inscriptions are also deleted.
3. Delete the sale order line linked to pack inscriptions and verify that the inscriptions are NOT deleted, but their `psale_order_line_id` field is set to null.
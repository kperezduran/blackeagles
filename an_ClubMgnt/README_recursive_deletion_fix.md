# Fix for Recursive Deletion Issue in an_ClubMgnt Module

## Issue Description

There was an infinite recursion loop when deleting sale order lines that had inscriptions:

1. When a sale order line was deleted, it tried to delete all its inscriptions
2. When an inscription was deleted, it tried to delete its sale order line
3. This created an infinite loop that eventually caused a stack overflow error

The error trace showed this recursive pattern:
```
order_line.unlink() -> SaleOrderLine.unlink() -> inscription.unlink() -> 
ClubInscription.unlink() -> sale_order_line_id.unlink() -> SaleOrderLine.unlink() -> ...
```

## Solution

The solution involved modifying both `unlink` methods to break the recursive loop:

### 1. Modified `ClubInscription.unlink()` in `club_registration.py`

```python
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
```

### 2. Modified `SaleOrderLine.unlink()` in `sale_order.py`

```python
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
        
        # Now delete the detached inscriptions
        inscriptions.unlink()
    
    return result or True
```

## How It Works

The key to breaking the recursive loop is to ensure that when either a sale order line or an inscription is deleted, it doesn't immediately try to delete the other, which would trigger the recursive deletion.

1. In `ClubInscription.unlink()`:
   - Instead of directly deleting the `sale_order_line_id`, we store its ID for later processing
   - We skip the deletion of `psale_order_line_id` entirely
   - After deleting the inscriptions, we check if any of the stored sale order lines should be deleted
   - We use SQL to delete the sale order line directly, bypassing the ORM

2. In `SaleOrderLine.unlink()`:
   - We separate lines with and without inscriptions
   - For lines without inscriptions, we use the standard unlink method
   - For lines with inscriptions, we:
     - Detach the inscriptions from the sale order line to break the link
     - Delete the sale order line directly with SQL
     - Delete the detached inscriptions

## Testing

To test these changes:

1. Create a sale order with a line that has inscriptions
2. Delete the sale order line
3. Verify that both the sale order line and its inscriptions are deleted without errors

Alternatively, try to delete an inscription and verify that its sale order line is also deleted without errors.

## Note

This fix ensures that the deletion process works correctly without causing infinite recursion. It maintains the desired behavior where deleting a sale order line also deletes its inscriptions, and deleting an inscription also deletes its sale order line (if it has no other inscriptions), but it does so in a way that avoids the recursive loop.
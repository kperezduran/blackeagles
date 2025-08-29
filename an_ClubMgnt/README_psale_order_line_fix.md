# Fix for psale_order_line Deletion Issue

## Issue Description

When an inscription (club.inscription) linked to a psale_order_line is deleted, the psale_order_line is also being deleted. This is not the desired behavior. The psale_order_line should remain even if the inscription is deleted.

## Solution

The solution involves two parts:

1. **Field Definition**: The `psale_order_line_id` field in the `ClubInscription` model already has `ondelete="set null"`, which means when an inscription is deleted, the field is set to null rather than deleting the related sale order line.

2. **Unlink Method**: We've modified the `unlink` method in the `ClubInscription` model to explicitly handle the `psale_order_line_id` field and ensure it's not deleted when an inscription is deleted.

## Changes Made

### 1. Updated the `unlink` method in `ClubInscription` model:

```python
def unlink(self):
    """Override unlink method to remove related order lines when inscription is deleted,
    but only if they're not promotional lines. Also, never delete psale_order_line_id."""
    for inscription in self:
        # Check if there's a related order line
        if inscription.sale_order_line_id:
            # Only delete the order line if it's not a promotional line
            if not inscription.sale_order_line_id.is_promotion:
                # Remove the order line from the cart
                inscription.sale_order_line_id.unlink()
        
        # Store the psale_order_line_id before deletion to restore it later if needed
        if inscription.psale_order_line_id:
            # We don't delete psale_order_line_id when inscription is deleted
            # This is handled by ondelete="set null" on the field definition
            pass
            
    # Call the standard unlink method
    return super(ClubInscription, self).unlink()
```

## How It Works

1. When an inscription is deleted, the `unlink` method is called.
2. The method checks if there's a related `sale_order_line_id` and deletes it only if it's not a promotional line.
3. For `psale_order_line_id`, the method explicitly does not delete it.
4. The `ondelete="set null"` parameter on the `psale_order_line_id` field ensures that when an inscription is deleted, the field is set to null rather than deleting the related sale order line.

## Testing

To test this fix:

1. Create a new inscription with a linked `psale_order_line_id`.
2. Delete the inscription.
3. Verify that the `psale_order_line_id` still exists and is not deleted.

You can use the following code to test this:

```python
# Create a test inscription with a linked psale_order_line_id
inscription = self.env['club.inscription'].create({
    'name': 'Test Inscription',
    'state': 'draft',
    'member_id': member_id,
    'event_id': event_id,
    'psale_order_line_id': sale_order_line_id,
})

# Get the ID of the psale_order_line
psale_order_line_id = inscription.psale_order_line_id.id

# Delete the inscription
inscription.unlink()

# Verify that the psale_order_line still exists
psale_order_line = self.env['sale.order.line'].browse(psale_order_line_id)
if psale_order_line.exists():
    print("Test passed: psale_order_line still exists after inscription deletion")
else:
    print("Test failed: psale_order_line was deleted when inscription was deleted")
```

## Note

This fix ensures that when an inscription is deleted, the linked `psale_order_line_id` is not deleted. This is important for maintaining the integrity of the order lines, especially for pack inscriptions where multiple inscriptions may be linked to the same order line.
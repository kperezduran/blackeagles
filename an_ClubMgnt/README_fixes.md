# Fixes for Club Management Module Issues

This document describes the fixes implemented to address several issues in the Club Management module.

## Issue 1: Product Attributes Not Being Applied

**Problem**: When selecting product attributes (like size "164 cm" and "43-45" for shoe size), these selections weren't being properly saved or applied.

**Fix**: 
- The `get_combination_info` method in `club_page.py` was already implemented to avoid passing the combination parameter directly to `_get_combination_info` to prevent an AttributeError.
- We've ensured that the selected attribute values are properly mapped to the member's `taille` and `pointure` fields in the `select_product_variants` method.

## Issue 2: Second Inscription Without Name

**Problem**: When creating a second inscription, it was being created without a proper name.

**Fix**:
- In both `create_registration` and `create_registration_stage` methods, the inscription name was being created by concatenating `member.member_name` and `member.member_surname` without any space in between.
- We've added a space between these values to ensure the name is properly formatted: `member.member_name + ' ' + member.member_surname`.

## Issue 3: Product Lines Not Being Deleted When Inscriptions Are Removed

**Problem**: When deleting an event registration (inscription), the associated product line in the cart wasn't being removed.

**Fix**:
- The `sale_order_line_id` field in the `ClubInscription` model was defined with `ondelete="cascade"`, which means that when the order line is deleted, the inscription should also be deleted. This is the opposite of what we want.
- We've changed this to `ondelete="set null"` to prevent the inscription from being deleted when the order line is deleted.
- The `unlink` method in the `ClubInscription` model already had logic to delete the associated order line when the inscription is deleted, but only if it's not a promotional line. With the `ondelete` change, this should now work correctly.

## Issue 4: Product Lines Being Editable When They Shouldn't Be

**Problem**: Product lines in the cart were editable when they shouldn't be.

**Fix**:
- We've modified the `_create_orderLine` method to set the `is_promotion` field to `True` for all inscription-related lines, not just promotional ones.
- This will make all inscription-related lines non-editable in the cart, as the cart template uses this field to determine whether a line should be editable.

## Testing

To test these fixes:

1. Create a new inscription and verify that the name is properly formatted.
2. Select product attributes and verify that they are properly applied to the product and saved to the member's profile.
3. Delete an inscription and verify that the associated product line is also deleted from the cart.
4. Check that inscription-related lines in the cart are not editable.

## Note

These fixes address the specific issues reported, but there might be other related issues that weren't identified. If you encounter any other issues, please report them for further investigation.
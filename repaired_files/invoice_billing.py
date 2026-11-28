def compute_final_amount(subtotal: float, tax_rate: float, discount: float = 0.0) -> float:
    """Calculate the final amount for an invoice.

    Args:
        subtotal: The base amount before tax and discount.
        tax_rate: The tax rate expressed as a decimal (e.g., 0.15 for 15%).
        discount: The discount amount to subtract from the total (default 0.0).

    Returns:
        The final amount after applying tax and discount, floored at zero.
    """
    # Apply tax to the subtotal, then subtract the discount.
    final_amount = subtotal + (subtotal * tax_rate) - discount
    # Ensure the final amount is not negative.
    if final_amount < 0:
        final_amount = 0.0
    return final_amount

def apply_percentage_coupon(total: float, percent: float) -> float:
    """Apply a percentage discount to a total amount.

    Args:
        total: The original total amount (must be non‑negative).
        percent: The discount percentage (must be between 0 and 100 inclusive).

    Returns:
        The total after applying the discount.

    Raises:
        ValueError: If ``total`` is negative or ``percent`` is outside the
            range [0, 100].
    """
    if total < 0:
        raise ValueError("Total must be non‑negative")
    if not (0 <= percent <= 100):
        raise ValueError("Percent must be between 0 and 100")

    discount = total * (percent / 100.0)
    return total - discount

def get_total_price(order_dict: dict) -> float:
    """Calculate the total price of all items in an order.

    Args:
        order_dict (dict): A dictionary representing an order. Expected to have an
            ``'items'`` key whose value is an iterable of item dictionaries, each
            containing a ``'price'`` key. If ``'items'`` is missing or ``None``,
            the function treats it as an empty list.

    Returns:
        float: The sum of the ``'price'`` values of all items. Returns ``0.0``
            when there are no items.
    """
    # Use an empty list if 'items' is None or not present.
    items = order_dict.get('items') or []
    # Sum the price of each item, defaulting missing 'price' to 0.
    total = sum(item.get('price', 0) for item in items)
    return float(total)

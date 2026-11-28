def reserve_stock(inventory: dict, sku: str, quantity: int) -> dict:
    """Reserve a given quantity of a SKU from the inventory.

    Args:
        inventory: Mapping of SKU identifiers to available stock counts.
        sku: The SKU identifier to reserve.
        quantity: The amount of stock to reserve.

    Returns:
        The updated inventory dictionary with the reserved quantity deducted.

    Raises:
        ValueError: If the requested quantity exceeds the available stock.
    """
    if quantity < 0:
        raise ValueError("Quantity to reserve must be non‑negative")

    current_stock = inventory.get(sku, 0)
    if quantity > current_stock:
        raise ValueError(f"Insufficient stock for SKU '{sku}'. Requested {quantity}, available {current_stock}.")

    inventory[sku] = current_stock - quantity
    return inventory

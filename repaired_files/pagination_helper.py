def paginate_items(items: list, page: int, page_size: int) -> dict:
    """Return a pagination slice of *items*.

    Parameters
    ----------
    items: list
        The full list of items to paginate.
    page: int
        One‑based page number (first page is 1).
    page_size: int
        Number of items per page.

    Returns
    -------
    dict
        A dictionary with keys:
        * ``items`` – the slice for the requested page
        * ``page`` – the page number requested
        * ``total`` – total number of items in the original list

    Raises
    ------
    ValueError
        If ``page`` or ``page_size`` is less than 1, or if the page is out of range.
    """
    if page < 1:
        raise ValueError("page must be >= 1")
    if page_size < 1:
        raise ValueError("page_size must be >= 1")

    start = (page - 1) * page_size
    if start >= len(items):
        raise ValueError("page is out of range")
    end = start + page_size
    return {
        "items": items[start:end],
        "page": page,
        "total": len(items),
    }

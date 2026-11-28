def is_token_valid(issued_at: float, ttl: float, current_time: float) -> bool:
    """Return ``True`` if the token is still valid at ``current_time``.

    A token is considered valid when the current time is **before or exactly at**
    the expiration moment, which is calculated as ``issued_at + ttl``.
    """
    return current_time <= issued_at + ttl

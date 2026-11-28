def compute_backoff_delay(attempt: int, base_delay: float = 1.0, max_delay: float = 30.0) -> float:
    """Calculate an exponential backoff delay.

    Parameters
    ----------
    attempt: int
        The retry attempt number (must be non‑negative). The value is used as the
        exponent for the backoff factor.
    base_delay: float, default 1.0
        The base delay in seconds.
    max_delay: float, default 30.0
        The maximum delay that may be returned.

    Returns
    -------
    float
        The backoff delay, capped at ``max_delay``.
    """
    if attempt < 0:
        raise ValueError("attempt must be non‑negative")

    # Exponential backoff: base_delay * 2**attempt
    delay = base_delay * (2 ** attempt)
    return min(delay, max_delay)

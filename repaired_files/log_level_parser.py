VALID_LEVELS = {'DEBUG': 10, 'INFO': 20, 'WARN': 30, 'ERROR': 40}

def parse_log_level(raw_level: str) -> int:
    """Parse a raw log level string and return its numeric value.

    The function normalises the input by stripping surrounding whitespace and
    converting it to upper‑case so that variations like ``"  info "`` are
    accepted. If the normalised level is not present in ``VALID_LEVELS`` the
    function falls back to the ``INFO`` level.
    """
    # Ensure we are working with a string; other types are considered invalid.
    if not isinstance(raw_level, str):
        raise TypeError("raw_level must be a string")

    # Normalise: remove surrounding whitespace and make upper‑case.
    normalized = raw_level.strip().upper()

    # Return the corresponding numeric level, defaulting to INFO if unknown.
    return VALID_LEVELS.get(normalized, VALID_LEVELS['INFO'])

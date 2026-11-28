def is_version_newer(current: str, candidate: str) -> bool:
    """Return ``True`` if *candidate* is a newer semantic version than *current*.

    The function parses the version strings into ``(major, minor, patch)`` integer
    tuples and compares them using normal tuple ordering, which correctly handles
    semantic versioning semantics.
    """
    def _to_tuple(v: str) -> tuple[int, int, int]:
        # Split the version string and convert each component to an int.
        # Missing components default to 0 (e.g., "1.2" -> (1, 2, 0)).
        parts = v.split('.')
        # Pad the list to ensure three components.
        while len(parts) < 3:
            parts.append('0')
        # Only consider the first three components; ignore any extra (e.g., prerelease).
        major, minor, patch = (int(p) for p in parts[:3])
        return major, minor, patch

    return _to_tuple(candidate) > _to_tuple(current)

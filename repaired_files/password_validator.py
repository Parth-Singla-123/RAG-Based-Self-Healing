def validate_password(password: str) -> bool:
    """Validate that a password meets the required security criteria.

    The password is considered valid if it:
    * Is at least 8 characters long
    * Contains at least one digit
    * Contains at least one uppercase letter
    """
    # Rule 1: minimum length
    if len(password) < 8:
        return False

    # Rule 2: at least one digit
    if not any(ch.isdigit() for ch in password):
        return False

    # Rule 3: at least one uppercase letter
    if not any(ch.isupper() for ch in password):
        return False

    # All checks passed
    return True

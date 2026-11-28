import hashlib

def compute_signature(payload: str, secret: str) -> str:
    """
    Compute a SHA-256 based signature for a webhook payload.

    The signature is the hex digest of the SHA-256 hash of the string
    ``"{payload}:{secret}"`` encoded as UTF-8.

    Args:
        payload: The request body or data to sign.
        secret: The secret key used for signing. Must be a non-empty string.

    Returns:
        The hexadecimal SHA-256 digest.

    Raises:
        ValueError: If ``secret`` is empty.
    """
    if not secret:
        raise ValueError("Secret must not be empty")
    message = f"{payload}:{secret}"
    return hashlib.sha256(message.encode('utf-8')).hexdigest()

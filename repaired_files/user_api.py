def get_user_data(user_id: int) -> dict:
    """Return a dictionary representing user data.

    Args:
        user_id (int): The unique identifier of the user.

    Returns:
        dict: A dictionary containing the user's id, name, and active status as a boolean.
    """
    return {
        "id": user_id,
        "name": "John Doe",
        "is_active": True,
    }

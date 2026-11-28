def build_user_query(table: str, filters: dict) -> str:
    """Build a SELECT query for *table* applying the given *filters*.

    Args:
        table: Name of the database table.
        filters: Mapping of column names to the values they must match.

    Returns:
        A SQL query string. If *filters* is empty, the query contains no WHERE clause.
    """
    if not filters:
        return f'SELECT * FROM {table}'
    # Build each condition as "column = 'value'"
    clauses = [f"{k} = '{v}'" for k, v in filters.items()]
    # Join conditions with AND to form a proper WHERE clause
    return f"SELECT * FROM {table} WHERE {' AND '.join(clauses)}"

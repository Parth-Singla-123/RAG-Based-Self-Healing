def slugify_title(title: str) -> str:
    """Convert a title string into a slug.

    The slug is all lowercase and words are separated by hyphens.
    Consecutive whitespace characters are collapsed into a single hyphen.
    """
    # Split on any whitespace to collapse multiple spaces, then join with hyphens
    return '-'.join(title.lower().split())

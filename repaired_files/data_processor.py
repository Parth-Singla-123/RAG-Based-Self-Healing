def calculate_moving_average(data: list[float], window_size: int) -> list[float]:
    """Calculate the moving average of *data* using a sliding window of size *window_size*.

    Returns a list where each element is the average of a consecutive ``window_size``
    elements from ``data``. If ``window_size`` is greater than the length of ``data``
    an empty list is returned.
    """
    if window_size <= 0:
        raise ValueError("window_size must be a positive integer")
    if window_size > len(data):
        return []
    return [
        sum(data[i : i + window_size]) / window_size
        for i in range(0, len(data) - window_size + 1)
    ]

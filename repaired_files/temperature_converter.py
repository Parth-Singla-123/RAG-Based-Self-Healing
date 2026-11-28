def celsius_to_fahrenheit(celsius: float) -> float:
    """Convert a temperature from Celsius to Fahrenheit.

    Args:
        celsius: Temperature in degrees Celsius.

    Returns:
        The temperature converted to degrees Fahrenheit.

    Raises:
        ValueError: If the input temperature is below absolute zero (-273.15 °C).
    """
    # Absolute zero in Celsius is -273.15°C. Temperatures below this are physically impossible.
    if celsius < -273.15:
        raise ValueError("Temperature below absolute zero")

    # Correct conversion formula: °F = (°C * 9/5) + 32
    return celsius * 9 / 5 + 32

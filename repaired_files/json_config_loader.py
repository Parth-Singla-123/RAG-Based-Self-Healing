import json


def parse_service_config(raw_json: str) -> dict:
    """Parse a JSON string describing a service configuration.

    The expected JSON contains a ``host`` field and optionally a ``port`` field.
    * ``host`` is returned unchanged.
    * ``port`` is returned as an ``int``. If the field is missing, a default
      value of ``8000`` is used.
    """
    data = json.loads(raw_json)

    # Extract host – let a KeyError propagate if it is missing, as that is a
    # configuration error.
    host = data["host"]

    # Extract port, applying the default when the key is absent.
    raw_port = data.get("port")
    if raw_port is None:
        port = 8000
    else:
        # Convert the supplied value to an integer. It may already be an int
        # or a string representation of an int.
        try:
            port = int(raw_port)
        except (TypeError, ValueError) as exc:
            raise ValueError(f"Invalid port value: {raw_port!r}") from exc

    return {"host": host, "port": port}

class RateLimiter:
    def __init__(self, limit: int = 3):
        self.limit = limit
        self.requests = {}

    def allow_request(self, client_id: str) -> bool:
        # Initialize the request count for a new client if needed
        self.requests[client_id] = self.requests.get(client_id, 0) + 1
        return self.requests[client_id] <= self.limit

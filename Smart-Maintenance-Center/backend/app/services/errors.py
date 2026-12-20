class ServiceError(Exception):
    """Business-rule error carrying an HTTP status and a user-facing message.

    Messages are written in Arabic because they are returned to the client
    as-is in the ``detail`` field.
    """

    def __init__(self, status_code: int, detail: str):
        super().__init__(detail)
        self.status_code = status_code
        self.detail = detail

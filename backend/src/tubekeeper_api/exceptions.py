from litestar.exceptions import ClientException
from litestar.status_codes import HTTP_409_CONFLICT


class ConflictException(ClientException):
    status_code: int = HTTP_409_CONFLICT

    def __init__(self, detail: str):
        super().__init__(detail)

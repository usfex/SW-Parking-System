"""Who is logged in."""

from ..models import AuthenticationError, User


class Session:
    def __init__(self) -> None:
        self._user: User | None = None

    @property
    def is_active(self) -> bool:
        return self._user is not None

    @property
    def user(self) -> User:
        if self._user is None:
            raise AuthenticationError("Log in first.")
        return self._user

    def start(self, user: User) -> None:
        self._user = user

    def end(self) -> None:
        self._user = None

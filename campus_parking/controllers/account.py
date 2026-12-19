"""Sign-up, login and profile input."""

from ..models import User, UserRole, ValidationError
from ..services.accounts import AccountService
from .session import Session


class AccountController:
    def __init__(self, accounts: AccountService, session: Session):
        self._accounts = accounts
        self._session = session

    def create_account(
        self,
        role: UserRole,
        name: str,
        university_id: str,
        email: str,
        password: str,
        repeated_password: str,
    ) -> User:
        if password != repeated_password:
            raise ValidationError("The two passwords do not match.")
        return self._accounts.create_account(role, name, university_id, email, password)

    def login(self, email: str, password: str) -> User:
        user = self._accounts.authenticate(email, password)
        self._session.start(user)
        return user

    def resume(self, user_id: str) -> bool:
        """Continue a session the website has already verified. False if the account is gone."""
        user = self._accounts.find(user_id)
        if user:
            self._session.start(user)
        return user is not None

    def logout(self) -> None:
        self._session.end()

    def update_name(self, name: str) -> None:
        self._accounts.update_profile(self._session.user, name)

    def change_password(self, current: str, new: str, repeated: str) -> None:
        if new != repeated:
            raise ValidationError("The two new passwords do not match.")
        self._accounts.change_password(self._session.user, current, new)

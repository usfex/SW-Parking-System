"""Accounts and login (FR1, FR2)."""

from ..models import (
    AuthenticationError,
    BusinessRuleError,
    User,
    UserRole,
    ValidationError,
    create_user,
)
from ..models.validation import normalise_email, normalise_university_id, validate_password
from ..repositories.interfaces import UnitOfWork, UserRepository
from .security import PasswordHasher

SELF_SERVICE_ROLES = (UserRole.STUDENT, UserRole.EMPLOYEE)


class AccountService:
    def __init__(self, unit_of_work: UnitOfWork, users: UserRepository, hasher: PasswordHasher):
        self._unit_of_work = unit_of_work
        self._users = users
        self._hasher = hasher

    def create_account(
        self, role: UserRole, name: str, university_id: str, email: str, password: str
    ) -> User:
        """Public sign-up. Only student and employee accounts can be created this way."""
        if role not in SELF_SERVICE_ROLES:
            raise ValidationError("Choose student or university employee.")
        return self.provision(role, name, university_id, email, password)

    def provision(
        self, role: UserRole, name: str, university_id: str, email: str, password: str
    ) -> User:
        """Create an account with any role. Used for setup; the UI never calls it."""
        return self.add(role, name, university_id, email, self.hash_password(password))

    def hash_password(self, password: str) -> str:
        return self._hasher.hash(validate_password(password))

    def add(
        self, role: UserRole, name: str, university_id: str, email: str, password_hash: str
    ) -> User:
        email = normalise_email(email)
        university_id = normalise_university_id(university_id)
        with self._unit_of_work.transaction():
            if self._users.find_by_email(email):
                raise BusinessRuleError("An account with this email address already exists.")
            if self._users.find_by_university_id(university_id):
                raise BusinessRuleError("An account with this university ID already exists.")
            user = create_user(
                role, self._users.next_id(), name, university_id, email, password_hash
            )
            self._users.add(user)
        return user

    def find(self, user_id: str) -> User | None:
        return self._users.find_by_id(user_id)

    def is_registered(self, email: str) -> bool:
        return self._users.find_by_email(email) is not None

    def authenticate(self, email: str, password: str) -> User:
        user = self._users.find_by_email((email or "").strip().lower())
        if user is None or not self._hasher.verify(password or "", user.password_hash):
            # One message for both cases, so it does not reveal which emails are registered.
            raise AuthenticationError("The email or password is incorrect.")
        return user

    def update_profile(self, user: User, name: str) -> None:
        user.update_profile(name)
        self._users.update(user)

    def change_password(self, user: User, current: str, new: str) -> None:
        if not self._hasher.verify(current or "", user.password_hash):
            raise AuthenticationError("The current password is incorrect.")
        user.replace_password_hash(self.hash_password(new))
        self._users.update(user)

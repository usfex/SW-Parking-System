"""Errors the application expects. Their messages are safe to show to users."""


class ParkingError(Exception):
    """Base class for every expected application error."""


class ValidationError(ParkingError):
    """Input is missing or badly formed."""


class AuthenticationError(ParkingError):
    """The user is not logged in, or the credentials are wrong."""


class AuthorizationError(ParkingError):
    """The user's role does not allow this action."""


class BusinessRuleError(ParkingError):
    """The request is well formed but breaks a parking rule."""


class NotFoundError(ParkingError):
    """The requested record does not exist."""


class StorageError(ParkingError):
    """Saved data could not be read or written."""

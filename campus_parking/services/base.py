"""Shared service helpers."""

from collections.abc import Callable
from datetime import datetime

from ..models import Action, AuthorizationError, User

Clock = Callable[[], datetime]


def authorise(actor: User, action: Action) -> None:
    """Every protected operation calls this, so hiding a button is never the only defence."""
    if not actor.can(action):
        raise AuthorizationError(f"A {actor.role.value.lower()} cannot {action.value}.")

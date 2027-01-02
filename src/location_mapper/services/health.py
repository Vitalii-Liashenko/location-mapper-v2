import logging
from collections.abc import Callable, Mapping

logger = logging.getLogger(__name__)

# A check returns nothing and raises when its dependency cannot be used
HealthChecks = Mapping[str, Callable[[], None]]


def run_checks(checks: HealthChecks) -> dict[str, bool]:
    return {name: _passes(name, check) for name, check in checks.items()}


def _passes(name: str, check: Callable[[], None]) -> bool:
    try:
        check()
    except Exception as error:
        # Any failure means unavailable; not the message, it can carry connection details
        logger.warning("Health check of %s failed: %s", name, type(error).__name__)
        return False
    return True

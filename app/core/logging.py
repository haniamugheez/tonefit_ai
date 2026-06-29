"""Application logging configuration.

Provides a single place to configure log level/format (driven by ``DEBUG``) and
a ``get_logger`` helper so modules can obtain a namespaced logger instead of
using ``print``. Secrets and tokens must never be logged.
"""

import logging

from app.core.config import settings

_CONFIGURED = False


def setup_logging() -> None:
    """Configure root logging once. Level is DEBUG when settings.DEBUG is set."""
    global _CONFIGURED
    if _CONFIGURED:
        return
    logging.basicConfig(
        level=logging.DEBUG if settings.DEBUG else logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    _CONFIGURED = True


def get_logger(name: str) -> logging.Logger:
    """Return a module-level logger, ensuring logging is configured."""
    setup_logging()
    return logging.getLogger(name)

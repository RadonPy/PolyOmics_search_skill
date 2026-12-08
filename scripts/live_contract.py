"""Shared diagnostics for the public MCP checker."""


class CheckFailure(ValueError):
    """Controlled diagnostic safe to include in a receipt."""


def require(condition, reason):
    if not condition:
        raise CheckFailure(reason)

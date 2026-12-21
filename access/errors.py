"""Errors a caller of the data-access service can see. No claim data is carried in them."""


class Unauthenticated(Exception):
    """No valid token (HTTP 401)."""


class Refused(Exception):
    """The token is valid but the caller may not do this (HTTP 403). Also covers a claim that does not exist."""

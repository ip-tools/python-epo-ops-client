# -*- coding: utf-8 -*-
"""Exceptions raised by the OPS client."""

import logging

from requests.exceptions import HTTPError

log = logging.getLogger(__name__)


# Query errors
class InvalidInput(ValueError):
    """Raised when input is not supported by the requested service."""


class InvalidDate(InvalidInput):
    """Raised when a date is not a valid ``YYYYMMDD`` value."""


class MissingRequiredValue(InvalidInput):
    """Raised when a required value is missing."""


class InvalidReferenceType(InvalidInput):
    """User supplied an invalid reference type."""


class InvalidEndpoint(InvalidInput):
    """User supplied an invalid endpoint."""


class InvalidConstituent(InvalidInput):
    """User supplied an invalid constituent."""


class InvalidRange(InvalidInput):
    """User supplied an invalid result range."""


# Number service error
class InvalidNumberConversion(InvalidInput):
    """Raised for an unsupported patent number conversion."""


# OPS quota errors
class IndividualQuotaPerHourExceeded(HTTPError):
    """Raised when the OPS individual hourly quota is exceeded."""


class RegisteredQuotaPerWeekExceeded(HTTPError):
    """Raised when the OPS registered weekly quota is exceeded."""


class ThrottlingControlQuotaExceeded(HTTPError):
    """Raised when OPS rejects a request due to throttling control."""

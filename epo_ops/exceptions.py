# -*- coding: utf-8 -*-
"""Exceptions raised by the OPS client."""

import logging

from requests.exceptions import HTTPError

log = logging.getLogger(__name__)


# Query errors
class InvalidDate(ValueError):
    """Raised when a date is not a valid ``YYYYMMDD`` value."""


class MissingRequiredValue(ValueError):
    """Raised when a required value is missing."""


# Number service error
class InvalidNumberConversion(ValueError):
    """Raised for an unsupported patent number conversion."""


# OPS quota errors
class IndividualQuotaPerHourExceeded(HTTPError):
    """Raised when the OPS individual hourly quota is exceeded."""


class RegisteredQuotaPerWeekExceeded(HTTPError):
    """Raised when the OPS registered weekly quota is exceeded."""


class ThrottlingControlQuotaExceeded(HTTPError):
    """Raised when OPS rejects a request due to throttling control."""

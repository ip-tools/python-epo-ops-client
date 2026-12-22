# -*- coding: utf-8 -*-

import logging

from requests.exceptions import HTTPError

log = logging.getLogger(__name__)


# Query errors
class InvalidInput(ValueError):
    """User supplied input that is not supported by the requested service."""


class InvalidDate(InvalidInput):
    """User used an invalid date."""


class MissingRequiredValue(InvalidInput):
    """User did not supply a required value."""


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
    """Invalid number conversion request."""


# OPS quota errors
class IndividualQuotaPerHourExceeded(HTTPError):
    """Quota per hour (approx 450MB) exceeded."""


class RegisteredQuotaPerWeekExceeded(HTTPError):
    """Quota per week (2.5GB) exceeded."""


class ThrottlingControlQuotaExceeded(HTTPError):
    """OPS throttling control rejected the request; back off and retry."""

# -*- coding: utf-8 -*-
"""Document identifier and request models."""

import logging
from collections.abc import Iterable
from datetime import datetime, timedelta

import requests

from .exceptions import InvalidDate, MissingRequiredValue
from .utils import quote, validate_date

log = logging.getLogger(__name__)


def _prepare_part(part):
    return "({0})".format(quote(part))


class BaseInput(object):
    """Base class for OPS document identifier formats."""

    def __init__(self, number, country_code, kind_code, date):
        """Validate and store identifier fields."""
        if not number:
            raise MissingRequiredValue("number must be present")
        self.number = number
        self.country_code = country_code
        self.kind_code = kind_code
        self.date = validate_date(date)

    def as_api_input(self):
        """Return the OPS query representation of this identifier."""
        parts = filter(
            None, [self.country_code, self.number, self.kind_code, self.date]
        )
        return ".".join(map(_prepare_part, parts))


class Original(BaseInput):
    """Original-format patent number for the number service."""

    def __init__(self, number, country_code=None, kind_code=None, date=None):
        """Create an original patent number identifier."""
        super(Original, self).__init__(number, country_code, kind_code, date)


class Docdb(BaseInput):
    """DOCDB document identifier, optionally holding multiple documents."""

    def __init__(self, number, country_code=None, kind_code=None, date=None):
        """Create a single DOCDB identifier or a bulk collection."""
        self.number = None
        self.country_code = None
        self.kind_code = None
        self.date = None
        self.data_points = None

        if isinstance(number, Iterable) and not isinstance(
            number, (str, bytes)
        ):
            if any(
                value is not None for value in (country_code, kind_code, date)
            ):
                raise TypeError(
                    "country_code, kind_code, and date are not supported "
                    "when passing multiple documents"
                )
            self.data_points = self._prepare_data_points(number)
            return

        if not all([number, country_code, kind_code]):
            raise MissingRequiredValue(
                "number, country_code, and kind_code must be present"
            )
        super(Docdb, self).__init__(number, country_code, kind_code, date)

    @staticmethod
    def _prepare_data_points(data_points):
        data_points = list(data_points)
        if not data_points:
            raise MissingRequiredValue("at least one document is required")

        return [
            Docdb._prepare_data_point(index, data_point)
            for index, data_point in enumerate(data_points)
        ]

    @staticmethod
    def _prepare_data_point(index, data_point):
        if isinstance(data_point, Docdb):
            if data_point.data_points is not None:
                raise TypeError(
                    "Data point {0} is already a multiple-document "
                    "Docdb".format(index)
                )
            return data_point
        if not isinstance(data_point, (list, tuple)):
            raise TypeError(
                "Data point {0} must be a Docdb instance or a "
                "tuple/list of number, country_code, kind_code, and "
                "optional date; got {1}".format(
                    index, type(data_point).__name__
                )
            )
        if len(data_point) not in (3, 4):
            raise TypeError(
                "Data point {0} must contain 3 or 4 values; got {1}".format(
                    index, len(data_point)
                )
            )
        try:
            return Docdb(*data_point)
        except (MissingRequiredValue, InvalidDate) as exc:
            raise type(exc)("Data point {0}: {1}".format(index, exc)) from exc

    def as_api_input(self):
        """Return one line per document in OPS query format."""
        if self.data_points is not None:
            return "\n".join(
                data_point.as_api_input() for data_point in self.data_points
            )
        return super(Docdb, self).as_api_input()


class Epodoc(BaseInput):
    """Epodoc document identifier."""

    def __init__(self, number, kind_code=None, date=None):
        """Create an Epodoc identifier."""
        super(Epodoc, self).__init__(number, None, kind_code, date)


class AccessToken(object):
    """OPS access token and its expiration time."""

    def __init__(self, response):
        """Parse an access-token response from OPS."""
        self._content = response.json()
        self.response = response
        self.token = self._content["access_token"]
        self.expiration = datetime.now() + timedelta(
            seconds=int(self._content["expires_in"])
        )

    @property
    def is_expired(self):
        """Return whether the token has expired."""
        return datetime.now() >= self.expiration


class Request(object):
    """Run requests through the configured middleware stack."""

    def __init__(self, middlewares, timeout=None):
        """Create a request runner for the given middlewares and timeout."""
        self.middlewares = middlewares
        self.timeout = timeout
        self.reset_env()

    @property
    def default_env(self):
        """Return a fresh middleware environment."""
        return {
            "cache-key": None,
            "from-cache": False,
            "is-cached": False,
            "response": None,
            "method": None,
        }

    def reset_env(self):
        """Reset the current middleware environment."""
        self.env = {}
        self.env.update(self.default_env)

    def post(self, url, data=None, **kwargs):
        """Send a POST request through the middleware chain."""
        return self._request(
            self._post_callback, url, data, method="POST", **kwargs
        )

    def get(self, url, data=None, **kwargs):
        """Send a GET request through the middleware chain."""
        return self._request(
            self._get_callback, url, data, method="GET", **kwargs
        )

    def _request(self, callback, url, data=None, method=None, **kwargs):
        self.reset_env()
        self.env["method"] = method

        for mw in self.middlewares:
            url, data, kwargs = mw.process_request(
                self.env, url, data, **kwargs
            )

        # Either get response from cache environment or request from upstream.
        # Compare against None: bool(<Response [404]>) is False, so `or`
        # would discard cached 4xx responses (see GH-24).
        response = self.env["response"]
        if response is None:
            response = callback(url, data, **kwargs)

        for mw in reversed(self.middlewares):
            response = mw.process_response(self.env, response)

        self.reset_env()
        return response

    def _post_callback(self, url, data, **kwargs):
        return requests.post(url, data, **kwargs, timeout=self.timeout)

    def _get_callback(self, url, data, **kwargs):
        return requests.get(url, **kwargs, timeout=self.timeout)

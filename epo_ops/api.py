# -*- coding: utf-8 -*-
"""OPS client and service request methods."""

import logging
import warnings
from base64 import b64encode
from typing import List, Optional, Union
from xml.etree import ElementTree as ET

import requests
from requests.exceptions import HTTPError

from . import exceptions
from .middlewares import Throttler
from .models import AccessToken, Docdb, Epodoc, Original, Request
from .validator import VALIDATOR

log = logging.getLogger(__name__)

DEFAULT_NETWORK_TIMEOUT = 10.0


class Client(object):
    """Client for the European Patent Office OPS v3.2 API.

    Handles access-token authentication and dispatches requests through the
    configured middleware stack.
    """

    __auth_url__ = "https://ops.epo.org/3.2/auth/accesstoken"
    __service_url_prefix__ = "https://ops.epo.org/3.2/rest-services"

    __family_path__ = "family"
    __images_path__ = "published-data/images"
    __legal_path__ = "legal"
    __number_path__ = "number-service"
    __published_data_path__ = "published-data"
    __published_data_search_path__ = "published-data/search"
    __register_path__ = "register"
    __register_search_path__ = "register/search"

    def __init__(
        self,
        key,
        secret,
        accept_type="xml",
        middlewares=None,
        timeout=DEFAULT_NETWORK_TIMEOUT,
        raise_for_status=True,
    ):
        """Create an OPS client.

        :param key: OPS consumer key.
        :param secret: OPS consumer secret.
        :param accept_type: Response media type: ``xml`` or ``json``.
        :param middlewares: Middleware instances; defaults to ``[Throttler()]``.
        :param timeout: Network timeout in seconds.
        :param raise_for_status: Raise on non-success HTTP responses.
        """
        self.accept_type = "application/{0}".format(accept_type)
        self.middlewares = middlewares
        if middlewares is None:
            self.middlewares = [Throttler()]
        self.request = Request(self.middlewares, timeout)
        self.key = key
        self.secret = secret
        self.timeout = timeout
        self.raise_for_status = raise_for_status
        self._access_token = None

    @property
    def validate(self):
        """Return the shared request validator."""
        return VALIDATOR

    def family(
        self,
        reference_type: str,
        input: Union[Docdb, Epodoc],
        endpoint=None,
        constituents: Optional[List[str]] = None,
    ) -> requests.Response:
        """Retrieve the extended patent family for a document.

        :param reference_type: One of ``publication``, ``application``, or
            ``priority``.
        :param input: Document number as ``Docdb`` or ``Epodoc``.
        :param endpoint: Deprecated and ignored.
        :param constituents: Optional list of ``biblio`` and/or ``legal``.
        :returns: The OPS response.
        """
        self.validate.reference_type(reference_type)
        self.validate.family_input(input)
        constituents = self.validate.family_constituents(constituents)

        if endpoint is not None:
            warnings.warn(
                "The `endpoint` argument is not used in this context and will be removed.",
                DeprecationWarning,
                stacklevel=2,
            )

        url = self._make_request_url(
            dict(
                service=self.__family_path__,
                reference_type=reference_type,
                input=input,
                endpoint=None,
                constituents=constituents,
                use_get=True,
            )
        )
        return self._make_request(
            url, None, params=input.as_api_input(), use_get=True
        )

    def image(
        self,
        path: str,
        range: int = 1,
        document_format: str = "application/tiff",
    ) -> requests.Response:
        """Retrieve one page of a document image.

        First obtain ``path`` with ``published_data(..., endpoint="images")``.

        :param path: Image path from the published-data response.
        :param range: Page number to retrieve.
        :param document_format: Image media type.
        :returns: The OPS response.
        """
        page = self.validate.image_request(path, range)
        return self._image_request(path, page, document_format)

    def legal(
        self,
        reference_type: str,
        input: Union[Docdb, Epodoc],
    ) -> requests.Response:
        """Retrieve legal status data for a document.

        :param reference_type: One of ``publication``, ``application``, or
            ``priority``.
        :param input: Document number as ``Docdb`` or ``Epodoc``.
        :returns: The OPS response.
        """
        self.validate.reference_type(reference_type)
        self.validate.legal_input(input)

        return self._service_request(
            dict(
                service=self.__legal_path__,
                reference_type=reference_type,
                input=input,
            )
        )

    def number(
        self,
        reference_type: str,
        input: Union[Original, Docdb, Epodoc],
        output_format: str,
    ) -> requests.Response:
        """Convert a patent number between original, Docdb, and Epodoc formats.

        Include the publication date when possible because number formatting can
        vary by date.

        :param reference_type: One of ``publication``, ``application``, or
            ``priority``.
        :param input: Document number as ``Original``, ``Docdb``, or ``Epodoc``.
        :param output_format: Target format: ``original``, ``epodoc``, or
            ``docdb``.
        :returns: The OPS response.
        """
        self.validate.reference_type(reference_type)
        self.validate.number_conversion(input, output_format)
        return self._service_request(
            dict(
                service=self.__number_path__,
                reference_type=reference_type,
                input=input,
                endpoint=output_format,
            )
        )

    def published_data(
        self,
        reference_type: str,
        input: Union[Docdb, Epodoc],
        endpoint="biblio",
        constituents: Optional[List[str]] = None,
    ) -> requests.Response:
        """Retrieve published-data content for a document.

        Images and fulltext use two steps: query the endpoint, then fetch the
        returned image path or content.

        :param reference_type: One of ``publication``, ``application``, or
            ``priority``.
        :param input: Document number as ``Docdb`` or ``Epodoc``; not
            ``Original``. Bulk input, as a list of documents or a
            multiple-document ``Docdb``, holds at most 100 documents, all in
            one format.
        :param endpoint: One of ``biblio``, ``equivalents``, ``full-cycle``,
            ``abstract``, ``claims``, ``description``, ``fulltext``, or
            ``images``.
        :param constituents: Optional constituents such as ``biblio``,
            ``abstract``, ``images``, or ``full-cycle``. Applies to ``biblio``
            and ``equivalents``.
        :returns: The OPS response.
        """
        if endpoint is None:
            endpoint = "biblio"
        self.validate.reference_type(reference_type)
        self.validate.published_data_input(input)
        self.validate.published_data_endpoint(endpoint)
        constituents = self.validate.published_data_constituents(
            endpoint, constituents
        )

        return self._service_request(
            dict(
                service=self.__published_data_path__,
                reference_type=reference_type,
                input=input,
                endpoint=endpoint,
                constituents=constituents,
            )
        )

    def published_data_search(
        self,
        cql: str,
        range_begin: int = 1,
        range_end: int = 25,
        constituents: Optional[List[str]] = None,
    ) -> requests.Response:
        """Search published patent data using CQL.

        :param cql: Common Query Language query string.
        :param range_begin: First result number.
        :param range_end: Last result number. A range holds at most 100
            results.
        :param constituents: Optional list of ``abstract``, ``biblio``, and/or
            ``full-cycle``.
        :returns: The OPS response.
        """
        self.validate.cql(cql)
        range_begin, range_end = self.validate.search_range(
            range_begin, range_end
        )
        constituents = self.validate.published_data_search_constituents(
            constituents
        )

        range = dict(key="X-OPS-Range", begin=range_begin, end=range_end)
        return self._search_request(
            dict(
                service=self.__published_data_search_path__,
                constituents=constituents,
            ),
            cql,
            range,
        )

    def register(
        self,
        reference_type: str,
        input: Epodoc,
        constituents: Optional[List[str]] = None,
    ) -> requests.Response:
        """Retrieve European Patent Register data for a document.

        :param reference_type: One of ``publication``, ``application``, or
            ``priority``.
        :param input: Document number as ``Epodoc``.
        :param constituents: Optional list of ``biblio``, ``events``,
            ``procedural-steps``, or ``upp``. Defaults to ``biblio``.
        :returns: The OPS response.
        """
        self.validate.reference_type(reference_type)
        self.validate.register_input(input)
        constituents = self.validate.register_constituents(constituents)
        constituents = constituents or ["biblio"]
        return self._service_request(
            dict(
                service=self.__register_path__,
                reference_type=reference_type,
                input=input,
                constituents=constituents,
            )
        )

    def register_search(
        self, cql: str, range_begin: int = 1, range_end: int = 25
    ) -> requests.Response:
        """Search European Patent Register data using CQL.

        :param cql: Common Query Language query string.
        :param range_begin: First result number.
        :param range_end: Last result number. A range holds at most 100
            results.
        :returns: The OPS response.
        """
        self.validate.cql(cql)
        range_begin, range_end = self.validate.search_range(
            range_begin, range_end
        )

        range = dict(key="Range", begin=range_begin, end=range_end)
        return self._search_request(
            {"service": self.__register_search_path__}, cql, range
        )

    @property
    def access_token(self):
        """Return a valid access token, acquiring it when needed."""
        # TODO: Custom auth handler plugin to requests?
        if (not self._access_token) or (
            self._access_token and self._access_token.is_expired
        ):
            self._acquire_token()
        return self._access_token

    def _acquire_token(self):
        headers = {
            "Authorization": "Basic {0}".format(
                b64encode(
                    "{0}:{1}".format(self.key, self.secret).encode("ascii")
                ).decode("ascii")
            ),
            "Content-Type": "application/x-www-form-urlencoded",
        }
        payload = {"grant_type": "client_credentials"}
        response = requests.post(
            self.__auth_url__,
            headers=headers,
            data=payload,
            timeout=self.timeout,
        )
        response.raise_for_status()
        self._access_token = AccessToken(response)

    def _check_for_rejection(self, response):
        if (response.status_code != requests.codes.forbidden) or (
            "X-Rejection-Reason" not in response.headers
        ):
            return response

        reasons = (
            "IndividualQuotaPerHour",
            "RegisteredQuotaPerWeek",
            "ThrottlingControlQuota",
        )

        rejection = response.headers["X-Rejection-Reason"]

        for reason in [r for r in reasons if r.lower() in rejection.lower()]:
            try:
                response.raise_for_status()
            except HTTPError as e:
                klass = getattr(exceptions, "{0}Exceeded".format(reason))
                e.__class__ = klass
                raise
        return response  # pragma: no cover

    def _check_for_exceeded_quota(self, response):
        warnings.warn(
            "_check_for_exceeded_quota is deprecated; "
            "use _check_for_rejection instead.",
            DeprecationWarning,
            stacklevel=2,
        )
        return self._check_for_rejection(response)

    def _make_request(
        self,
        url,
        data,
        extra_headers=None,
        params=None,
        use_get=False,
        is_retry=False,
    ):
        token = "Bearer {0}".format(self.access_token.token)
        headers = {
            "Accept": self.accept_type,
            "Content-Type": "text/plain",
            "Authorization": token,
        }
        headers.update(extra_headers or {})
        request_method = self.request.post
        if use_get:
            request_method = self.request.get

        response = request_method(
            url, data=data, headers=headers, params=params
        )
        if not is_retry and self._is_token_expired(response):
            self._acquire_token()
            return self._make_request(
                url,
                data,
                extra_headers,
                params=params,
                use_get=use_get,
                is_retry=True,
            )
        response = self._check_for_rejection(response)
        if self.raise_for_status:
            response.raise_for_status()
        return response

    # info: {
    #   use_get?: boolean = False
    #   service?: string,
    #   reference_type?: string,
    #   input?: BaseInput | BaseInput[],
    #   endpoint?: string,
    #   constituents?: string[]
    # }
    def _make_request_url(self, info):
        _input = info.get("input", None)
        input_format = (
            self.validate.input_format_name(_input) if _input else None
        )
        constituents = info.get("constituents") or []

        parts_pre = [
            self.__service_url_prefix__,
            info.get("service", None),
            info.get("reference_type", None),
            input_format,
        ]
        parts_post = [info.get("endpoint", None), ",".join(constituents)]

        if info.get("use_get", False):
            parts = parts_pre + [_input.as_api_input()] + parts_post
        else:
            parts = parts_pre + parts_post

        return "/".join(filter(None, parts))

    # Service requests
    # info: {service, reference_type, input, endpoint, constituents}
    def _service_request(self, info):
        _input = info["input"]
        if isinstance(_input, list):
            data = "\n".join([i.as_api_input() for i in _input])
            info["input"] = _input[0]
        else:
            data = _input.as_api_input()

        url = self._make_request_url(info)
        return self._make_request(url, data)

    # info: {service, constituents}
    def _search_request(self, info, cql, range):
        url = self._make_request_url(info)
        return self._make_request(
            url, {"q": cql}, {range["key"]: "{begin}-{end}".format(**range)}
        )

    def _image_request(self, path, range, document_format):
        url = self._make_request_url({"service": self.__images_path__})
        params = {"Range": range}
        data = path.replace(self.__images_path__ + "/", "")
        return self._make_request(
            url,
            data=data,
            extra_headers={"Accept": document_format},
            params=params,
        )

    def _is_token_expired(self, response):
        if response.status_code != requests.codes.bad:
            return False

        # FIXME: S314 Using `xml` to parse untrusted data is known to be vulnerable to XML attacks; use `defusedxml` equivalents
        message = ET.fromstring(response.content)  # noqa: S314
        return message.findtext("message") == "invalid_access_token"

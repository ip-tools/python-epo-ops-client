# -*- coding: utf-8 -*-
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

log = logging.getLogger(__name__)

DEFAULT_NETWORK_TIMEOUT = 10.0


class Client(object):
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

    __reference_types__ = ("publication", "application", "priority")
    __input_formats__ = ("original", "docdb", "epodoc")
    __published_data_endpoints__ = (
        "abstract",
        "biblio",
        "claims",
        "description",
        "equivalents",
        "fulltext",
        "images",
    )
    __family_constituents__ = ("biblio", "legal")
    __published_data_constituents__ = (
        "abstract",
        "biblio",
        "full-cycle",
        "images",
    )
    __published_data_search_constituents__ = (
        "abstract",
        "biblio",
        "full-cycle",
    )
    __register_constituents__ = (
        "biblio",
        "events",
        "procedural-steps",
        "upp",
    )
    __max_range_size__ = 100

    def __init__(
        self,
        key,
        secret,
        accept_type="xml",
        middlewares=None,
        timeout=DEFAULT_NETWORK_TIMEOUT,
        raise_for_status=True,
    ):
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

    def family(
        self,
        reference_type: str,
        input: Union[Docdb, Epodoc],
        endpoint=None,
        constituents: Optional[List[str]] = None,
    ) -> requests.Response:
        """
        Retrieves the patent numbers of the extended patent family related to the input (INPADOC family).

        Args:
            reference_type (str): Any of "publication", "application", or "priority".
            input (Epodoc or Docdb): The document number. Cannot be Original.
            endpoint (optional): None. Not applicable for family service.
            constituents (List[str], optional): List of "biblio", "legal" or both.
                                                Defaults to None.

        Returns:
            requests.Response: a requests.Response object.

        Examples:
            >>> response = client.family("publication", epo_ops.models.Epodoc("EP1000000"))
            >>> response
            <Response [200]>
            >>> len(response.text)
            8790

            >>> response_with_constituents = client.family("publication", epo_ops.models.Epodoc("EP1000000"), None, ["biblio", "legal"])
            >>> response_with_constituents
            <Response [200]>
            >>> len(response_with_constituents.text)
            160206
        """
        self._validate_reference_type(reference_type)
        self._validate_input(input, (Docdb, Epodoc), "family")
        constituents = self._validate_constituents(
            constituents, self.__family_constituents__, "family"
        )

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
        """
        Retrieve the image page for a given path, one page at a time.
        The path needs to be retrieved from the xml resulting from a prior inquiry using
        the published_data() service with the 'endpoint="images"' argument.

        Args:
            path (str): contained in the 'link' attribute of the document instance element (inquiry xml).
            range (int, optional): the number of the image page to be fetched. Defaults to 1.
            document_format (str, optional): depends on the inquiry response. Defaults to "application/tiff".

        Returns:
            requests.Response: a requests.Response object.
        """
        self._validate_image_request(path, range)
        return self._image_request(path, range, document_format)

    def legal(
        self,
        reference_type: str,
        input: Union[Original, Docdb, Epodoc],
    ) -> requests.Response:
        """
        Retrieval service for legal data.

        Args:
            reference_type (str): Any of "publication", "application", or "priority".
            input (Epodoc or Docdb): The document number as an Epodoc or Docdb data object.
        Returns:
            requests.Response: a requests.Response object.

        Examples:
            >>> response = client.legal("publication", epo_ops.models.Epodoc("EP1000000"))
            >>> response
            <Response [200]>
            >>> "ops:legal" in response.text
            True

        Note:
            This service provides access to legal status information for patents
            as documented in chapter 3.5 of the OPS v3.2 documentation.˜
        """
        self._validate_reference_type(reference_type)
        self._validate_input(input, (Docdb, Epodoc), "legal")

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
        """
        This service converts a patent number from one input format into another format.

        Args:
            reference_type (str): Any of "publication", "application", or "priority".
            input (Original, Epodoc or Docdb): The document number as a data object.
            output_format (str): Any of "original", "epodoc" or "docdb".

        Returns:
            requests.Response: a requests.Response object.


        Examples:
            # from JP original to docdb
            >>> response = client.number(
                    "application",
                    Original(number="2006-147056", country_code="JP", kind_code="A", date="20060526"),
                    "docdb,
                )

            # from US original to epodoc
            >>> response = client.number(
                    "application",
                    Original("08/921,321", "US", "A", "19970829"),
                    "epodoc",
                )

            # from PCT original to docdb
            >>> response = client.number(
                    "application",
                    Original("PCT/GB02/04635", date="19970829"),
                    "docdb",
                )

        Use-cases:
            Given that other OPS services use only the Epodoc or Docdb format,
            the general use-case of this method is to convert the Original format
            into either the Docdb or the Epodoc format.

        Note:
            It is especially important to include the date of publication in the input
            whenever possible because number formatting may vary depending on the date.
        """
        possible_conversions = {
            "docdb": ["original", "epodoc"],
            "epodoc": ["original"],
            "original": ["docdb", "epodoc"],
        }
        self._validate_reference_type(reference_type)
        self._validate_input(input, (Original, Docdb, Epodoc), "number")
        if output_format not in self.__input_formats__:
            raise exceptions.InvalidNumberConversion(
                "output_format must be one of {0}; got {1!r}".format(
                    ", ".join(repr(value) for value in self.__input_formats__),
                    output_format,
                )
            )

        input_format = self._input_format_name(input)
        if output_format not in possible_conversions[input_format]:
            raise exceptions.InvalidNumberConversion(
                "Cannot convert from {0} to {1}".format(
                    input_format, output_format
                )
            )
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
        """
        Retrieval service for published data.

        Args:
            reference_type (str): Any of "publication", "application", or "priority".
            input (Epodoc or Docdb): The document number as a Epodoc or Docdb data object.
            endpoint (str, optional): "biblio", "equivalents", "abstract", "claims", "description",
                                      "fulltext", "images". Defaults to "biblio".
            constituents (list[str], optional): List of "biblio", "abstract", "images", "full-cycle".

        Returns:
            requests.Response: a requests.Response object.

        Note:
        1) input cannot be a models.Original
        2) only the endpoint "biblio" or "equivalents" use the constituents parameter.
           Use the `endpoint` argument to retrieve "abstract", "claims", "description",
           "fulltext", or "images" data.
        3) the images and fulltext retrieval require a two-step process: inquiry, then retrieval, e.g.
           - client.published_data(..., endpoint='images',...) to retrieve the image path, then
           - client.image(path=...)
        """
        self._validate_reference_type(reference_type)
        self._validate_input(
            input, (Docdb, Epodoc), "published-data", allow_bulk=True
        )
        self._validate_published_data_endpoint(endpoint)
        constituents = self._validate_published_data_constituents(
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
        """
        Performs a bibliographic search ussing common query language (CQL) to retrieve the data.
        Possible constituents: "abstract", "biblio" and/or "full-cycle".
        """
        self._validate_cql(cql)
        self._validate_range(range_begin, range_end)
        constituents = self._validate_constituents(
            constituents,
            self.__published_data_search_constituents__,
            "published-data search",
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
        """
        Provides the interface for the European Patent Register online service for retrieving all
        the publicly available information on published European patent applications and
        international PCT applications designating the EPO as they pass through the grant procedure.

        Possible constituents: "biblio", "events", "procedural-steps" or "upp".

        Notes:
        1) Only the Epodoc input format is supported
        2) the default behaviour of the register retrieval is biblio, so you don't have to add the
           biblio constituent if you want to retrieve only bibliographic data.
        """
        self._validate_reference_type(reference_type)
        self._validate_input(input, (Epodoc,), "register")
        constituents = self._validate_constituents(
            constituents, self.__register_constituents__, "register"
        )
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
        """
        Use this service to find specific register data
        that is part of the public aspect of the patent lifecycle.

        Example:
            >>> response = client.register_search(cql="pa=IBM", range_begin=1, range_end=25)
            >>> print(response.text)

        """
        self._validate_cql(cql)
        self._validate_range(range_begin, range_end)

        range = dict(key="Range", begin=range_begin, end=range_end)
        return self._search_request(
            {"service": self.__register_search_path__}, cql, range
        )

    @property
    def access_token(self):
        # TODO: Custom auth handler plugin to requests?
        if (not self._access_token) or (
            self._access_token and self._access_token.is_expired
        ):
            self._acquire_token()
        return self._access_token

    @staticmethod
    def _input_format_name(input):
        for klass in (Original, Docdb, Epodoc):
            if isinstance(input, klass):
                return klass.__name__.lower()
        return input.__class__.__name__.lower()

    @staticmethod
    def _format_allowed(values):
        return ", ".join(repr(value) for value in values)

    @staticmethod
    def _format_input_types(allowed_types):
        names = [klass.__name__ for klass in allowed_types]
        if len(names) == 1:
            return names[0]
        return "{0} or {1}".format(", ".join(names[:-1]), names[-1])

    def _validate_reference_type(self, reference_type):
        if reference_type not in self.__reference_types__:
            raise exceptions.InvalidReferenceType(
                "reference_type must be one of {0}; got {1!r}".format(
                    self._format_allowed(self.__reference_types__),
                    reference_type,
                )
            )

    def _validate_input(self, input, allowed_types, service, allow_bulk=False):
        if allow_bulk and isinstance(input, list):
            inputs = input
        else:
            inputs = [input]

        if not inputs:
            raise exceptions.InvalidInput(
                "input must not be empty for the {0} service".format(service)
            )

        for item in inputs:
            self._validate_input_item(item, allowed_types, service)

    def _validate_input_item(self, input, allowed_types, service):
        if input is None:
            raise exceptions.MissingRequiredValue(
                "input is required for the {0} service".format(service)
            )
        if isinstance(input, Original) and Original not in allowed_types:
            raise exceptions.InvalidInput(
                "The {0} service does not support Original input. "
                "Use {1} input, or convert the number with "
                "Client.number() first.".format(
                    service,
                    self._format_input_types(allowed_types),
                )
            )
        if not isinstance(input, allowed_types):
            raise exceptions.InvalidInput(
                "The {0} service requires {1} input; got {2}.".format(
                    service,
                    self._format_input_types(allowed_types),
                    type(input).__name__,
                )
            )

    def _validate_constituents(self, constituents, allowed, service):
        if constituents is None:
            return None
        if isinstance(constituents, str):
            raise exceptions.InvalidConstituent(
                "constituents must be a list of strings, not a single "
                "string; did you mean constituents=[{0!r}]?".format(
                    constituents
                )
            )
        if not isinstance(constituents, (list, tuple, set)):
            raise exceptions.InvalidConstituent(
                "constituents must be a list of strings; got {0!r}".format(
                    constituents
                )
            )

        values = list(constituents)
        for constituent in values:
            if not isinstance(constituent, str):
                raise exceptions.InvalidConstituent(
                    "each constituent must be a string; got {0!r}".format(
                        constituent
                    )
                )
            if constituent not in allowed:
                self._raise_invalid_constituent(constituent, allowed, service)
        return values

    def _raise_invalid_constituent(self, constituent, allowed, service):
        if constituent in self.__published_data_endpoints__:
            raise exceptions.InvalidConstituent(
                "{0!r} is an endpoint, not a constituent. "
                "If you are using Client.published_data(), pass it as "
                "endpoint={0!r} instead.".format(constituent)
            )
        raise exceptions.InvalidConstituent(
            "The {0} service does not support constituent {1!r}. "
            "Valid constituents are: {2}.".format(
                service,
                constituent,
                self._format_allowed(allowed),
            )
        )

    def _validate_published_data_endpoint(self, endpoint):
        if endpoint is None:
            return
        if endpoint not in self.__published_data_endpoints__:
            if endpoint in self.__published_data_constituents__:
                raise exceptions.InvalidEndpoint(
                    "{0!r} is a constituent, not an endpoint. "
                    "If you are using Client.published_data(), pass it "
                    "using constituents=[{0!r}] instead.".format(endpoint)
                )
            raise exceptions.InvalidEndpoint(
                "endpoint must be one of {0}; got {1!r}".format(
                    self._format_allowed(self.__published_data_endpoints__),
                    endpoint,
                )
            )

    def _validate_published_data_constituents(self, endpoint, constituents):
        if constituents is None:
            return None

        constituents = self._validate_constituents(
            constituents,
            self.__published_data_constituents__,
            "published-data",
        )
        if constituents and endpoint not in (None, "biblio", "equivalents"):
            raise exceptions.InvalidConstituent(
                "constituents are only supported for the 'biblio' and "
                "'equivalents' endpoints; endpoint {0!r} does not accept "
                "constituents.".format(endpoint)
            )
        return constituents

    def _validate_image_request(self, path, range):
        if not isinstance(path, str) or not path.strip():
            raise exceptions.MissingRequiredValue(
                "path must be a non-empty string"
            )
        if not isinstance(range, int) or isinstance(range, bool) or range < 1:
            raise exceptions.InvalidRange(
                "range must be a positive integer; got {0!r}".format(range)
            )

    def _validate_cql(self, cql):
        if not isinstance(cql, str) or not cql.strip():
            raise exceptions.MissingRequiredValue(
                "cql must be a non-empty string"
            )

    def _validate_range(self, range_begin, range_end):
        for name, value in (
            ("range_begin", range_begin),
            ("range_end", range_end),
        ):
            if not isinstance(value, int) or isinstance(value, bool):
                raise exceptions.InvalidRange(
                    "{0} must be an integer; got {1!r}".format(name, value)
                )
        if range_begin < 1:
            raise exceptions.InvalidRange(
                "range_begin must be at least 1; got {0!r}".format(range_begin)
            )
        if range_end < range_begin:
            raise exceptions.InvalidRange(
                "range_end must be greater than or equal to range_begin; "
                "got {0!r} and {1!r}".format(range_begin, range_end)
            )
        if range_end - range_begin + 1 > self.__max_range_size__:
            raise exceptions.InvalidRange(
                "range must contain at most {0} results; got {1!r}-{2!r}".format(
                    self.__max_range_size__, range_begin, range_end
                )
            )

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

    def _check_for_exceeded_quota(self, response):
        if (response.status_code != requests.codes.forbidden) or (
            "X-Rejection-Reason" not in response.headers
        ):
            return response

        reasons = ("IndividualQuotaPerHour", "RegisteredQuotaPerWeek")

        rejection = response.headers["X-Rejection-Reason"]

        for reason in [r for r in reasons if r.lower() in rejection.lower()]:
            try:
                response.raise_for_status()
            except HTTPError as e:
                klass = getattr(exceptions, "{0}Exceeded".format(reason))
                e.__class__ = klass
                raise
        return response  # pragma: no cover

    def _make_request(
        self, url, data, extra_headers=None, params=None, use_get=False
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
        response = self._check_for_expired_token(response)
        response = self._check_for_exceeded_quota(response)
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
        input_format = self._input_format_name(_input) if _input else None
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

    def _check_for_expired_token(self, response):
        if response.status_code != requests.codes.bad:
            return response

        # FIXME: S314 Using `xml` to parse untrusted data is known to be vulnerable to XML attacks; use `defusedxml` equivalents
        message = ET.fromstring(response.content)  # noqa: S314
        if message.findtext("message") == "invalid_access_token":
            self._acquire_token()
            response = self._make_request(
                response.request.url, response.request.body
            )
        return response

# -*- coding: utf-8 -*-

"""Request argument validation for the OPS client."""

import operator

from . import exceptions
from .models import Docdb, Epodoc, Original

REFERENCE_TYPES = ("publication", "application", "priority")
PUBLISHED_DATA_SERVICE = "published-data"
PUBLISHED_DATA_ENDPOINTS = (
    "abstract",
    "biblio",
    "claims",
    "description",
    "equivalents",
    "full-cycle",
    "fulltext",
    "images",
)
# Published-data endpoints that accept constituents.
CONSTITUENT_ENDPOINTS = ("biblio", "equivalents")
FAMILY_INPUT_TYPES = (Docdb, Epodoc)
LEGAL_INPUT_TYPES = (Docdb, Epodoc)
NUMBER_INPUT_TYPES = (Original, Docdb, Epodoc)
# The number service accepts every document model, so its input types
# are the full list of OPS input formats.
INPUT_FORMATS = tuple(model.__name__.lower() for model in NUMBER_INPUT_TYPES)
PUBLISHED_DATA_INPUT_TYPES = (Docdb, Epodoc)
REGISTER_INPUT_TYPES = (Epodoc,)
FAMILY_CONSTITUENTS = ("biblio", "legal")
PUBLISHED_DATA_CONSTITUENTS = (
    "abstract",
    "biblio",
    "full-cycle",
    "images",
)
PUBLISHED_DATA_SEARCH_CONSTITUENTS = (
    "abstract",
    "biblio",
    "full-cycle",
)
REGISTER_CONSTITUENTS = (
    "biblio",
    "events",
    "procedural-steps",
    "upp",
)
MAX_RANGE_SIZE = 100
# OPS limits bulk retrieval through published-data to 100 documents.
MAX_BULK_SIZE = 100
NUMBER_CONVERSIONS = {
    "docdb": ("original", "epodoc"),
    "epodoc": ("original",),
    "original": ("docdb", "epodoc"),
}


class Validator(object):
    """Validate request arguments before they are sent to OPS."""

    @staticmethod
    def input_format_name(document):
        """Return the OPS input format name for a validated document model.

        Callers pass a document that single_document_input already accepted,
        so it is always an instance of one of NUMBER_INPUT_TYPES.
        """
        return next(
            model.__name__.lower()
            for model in NUMBER_INPUT_TYPES
            if isinstance(document, model)
        )

    @staticmethod
    def _format_allowed(values):
        """Format allowed string values for error messages."""
        return ", ".join(repr(value) for value in values)

    @staticmethod
    def _format_input_types(allowed_types):
        """Format allowed document classes for error messages."""
        names = [model.__name__ for model in allowed_types]
        if len(names) == 1:
            return names[0]
        return "{0} or {1}".format(", ".join(names[:-1]), names[-1])

    @staticmethod
    def _as_int(value):
        """Return the integer index for a value, or None when invalid."""
        if isinstance(value, bool):
            return None
        try:
            return operator.index(value)
        except TypeError:
            return None

    @staticmethod
    def _is_multiple_document_input(document):
        """Return whether a Docdb holds more than one document."""
        return (
            isinstance(document, Docdb)
            and document.data_points is not None
            and len(document.data_points) > 1
        )

    @staticmethod
    def _non_empty_str(value):
        """Return whether a value is a non-empty string."""
        return isinstance(value, str) and bool(value.strip())

    def reference_type(self, reference_type):
        """Validate an OPS reference type."""
        if reference_type not in REFERENCE_TYPES:
            raise exceptions.InvalidReferenceType(
                "reference_type must be one of {0}; got {1!r}".format(
                    self._format_allowed(REFERENCE_TYPES), reference_type
                )
            )

    def document_input(
        self, document, allowed_types, service, allow_bulk=False
    ):
        """Validate a document, or a list of documents, for a service."""
        if allow_bulk and isinstance(document, list):
            documents = document
        else:
            documents = [document]

        if not documents:
            raise exceptions.InvalidInput(
                "input must not be empty for the {0} service".format(service)
            )

        for item in documents:
            self.single_document_input(item, allowed_types, service)
            if not allow_bulk and self._is_multiple_document_input(item):
                raise exceptions.InvalidInput(
                    "The {0} service accepts a single document; got a "
                    "Docdb with {1} documents.".format(
                        service, len(item.data_points)
                    )
                )

        # A multiple-document Docdb counts once per document it holds.
        size = sum(
            len(item.data_points)
            if self._is_multiple_document_input(item)
            else 1
            for item in documents
        )
        if size > MAX_BULK_SIZE:
            raise exceptions.InvalidInput(
                "bulk input must contain at most {0} documents; got {1}".format(
                    MAX_BULK_SIZE, size
                )
            )

        formats = {self.input_format_name(item) for item in documents}
        if len(formats) > 1:
            raise exceptions.InvalidInput(
                "bulk input must use a single format; got {0}".format(
                    self._format_allowed(sorted(formats))
                )
            )

    def single_document_input(self, document, allowed_types, service):
        """Validate a single document model for a service."""
        if document is None:
            raise exceptions.MissingRequiredValue(
                "input is required for the {0} service".format(service)
            )
        if isinstance(document, Original) and Original not in allowed_types:
            raise exceptions.InvalidInput(
                "The {0} service does not support Original input. "
                "Use {1} input, or convert the number with "
                "Client.number() first.".format(
                    service,
                    self._format_input_types(allowed_types),
                )
            )
        if not isinstance(document, allowed_types):
            raise exceptions.InvalidInput(
                "The {0} service requires {1} input; got {2}.".format(
                    service,
                    self._format_input_types(allowed_types),
                    type(document).__name__,
                )
            )

    def family_input(self, document):
        """Validate a document for the family service."""
        self.document_input(document, FAMILY_INPUT_TYPES, "family")

    def legal_input(self, document):
        """Validate a document for the legal service."""
        self.document_input(document, LEGAL_INPUT_TYPES, "legal")

    def number_input(self, document):
        """Validate a document for the number service."""
        self.document_input(document, NUMBER_INPUT_TYPES, "number")

    def published_data_input(self, document):
        """Validate one or more documents for the published-data service."""
        self.document_input(
            document,
            PUBLISHED_DATA_INPUT_TYPES,
            PUBLISHED_DATA_SERVICE,
            allow_bulk=True,
        )

    def register_input(self, document):
        """Validate a document for the register service."""
        self.document_input(document, REGISTER_INPUT_TYPES, "register")

    def constituents(self, constituents, allowed, service, endpoint=None):
        """Validate a constituent list against allowed values."""
        if constituents is None:
            return None
        if isinstance(constituents, str):
            self._single_string_constituents(constituents, allowed)
        if not isinstance(constituents, (list, tuple)):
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
                self._invalid_constituent(
                    constituent, allowed, service, endpoint
                )
        return values

    @staticmethod
    def _single_string_constituents(constituents, allowed):
        """Raise an error for a string passed instead of a list."""
        message = (
            "constituents must be a list of strings, not a single "
            "string; got {0!r}"
        )
        # Suggest only a call that would pass validation.
        if constituents in allowed:
            message += "; did you mean constituents=[{0!r}]?"
        raise exceptions.InvalidConstituent(message.format(constituents))

    def _invalid_constituent(
        self, constituent, allowed, service, endpoint=None
    ):
        """Raise an informative error for an unsupported constituent."""
        # Skip the hint when the caller already passed this endpoint.
        if (
            service == PUBLISHED_DATA_SERVICE
            and constituent in PUBLISHED_DATA_ENDPOINTS
            and constituent != endpoint
        ):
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

    def family_constituents(self, constituents):
        """Validate constituents for the family service."""
        return self.constituents(constituents, FAMILY_CONSTITUENTS, "family")

    def published_data_search_constituents(self, constituents):
        """Validate constituents for the published-data search service."""
        return self.constituents(
            constituents,
            PUBLISHED_DATA_SEARCH_CONSTITUENTS,
            "published-data search",
        )

    def register_constituents(self, constituents):
        """Validate constituents for the register service."""
        return self.constituents(
            constituents, REGISTER_CONSTITUENTS, "register"
        )

    def published_data_endpoint(self, endpoint):
        """Validate a published-data endpoint."""
        if endpoint not in PUBLISHED_DATA_ENDPOINTS:
            raise exceptions.InvalidEndpoint(
                "endpoint must be one of {0}; got {1!r}".format(
                    self._format_allowed(PUBLISHED_DATA_ENDPOINTS),
                    endpoint,
                )
            )

    def published_data_constituents(self, endpoint, constituents):
        """Validate published-data constituents for an endpoint."""
        if constituents is None:
            return None

        # Check the endpoint first. Otherwise endpoint="description" with
        # constituents=["description"] or constituents="description" gets
        # a hint to pass it as endpoint='description', which the caller
        # already did. An empty list or tuple adds no constituents.
        if endpoint not in CONSTITUENT_ENDPOINTS and not _is_empty_sequence(
            constituents
        ):
            raise exceptions.InvalidConstituent(
                "constituents are only supported for the {0} endpoints; "
                "endpoint {1!r} does not accept constituents.".format(
                    " and ".join(repr(name) for name in CONSTITUENT_ENDPOINTS),
                    endpoint,
                )
            )
        return self.constituents(
            constituents,
            PUBLISHED_DATA_CONSTITUENTS,
            PUBLISHED_DATA_SERVICE,
            endpoint,
        )

    def image_request(self, path, page):
        """Validate an image path and page number and return the page."""
        if not self._non_empty_str(path):
            raise exceptions.MissingRequiredValue(
                "path must be a non-empty string"
            )
        normalized = self._as_int(page)
        if normalized is None or normalized < 1:
            raise exceptions.InvalidRange(
                "range must be a positive integer; got {0!r}".format(page)
            )
        return normalized

    def cql(self, cql):
        """Validate a non-empty CQL query string."""
        if not self._non_empty_str(cql):
            raise exceptions.MissingRequiredValue(
                "cql must be a non-empty string; got {0!r}".format(cql)
            )

    def search_range(self, range_begin, range_end):
        """Validate a search range and return its normalized bounds."""
        begin = self._as_int(range_begin)
        end = self._as_int(range_end)
        if begin is None:
            raise exceptions.InvalidRange(
                "range_begin must be an integer; got {0!r}".format(range_begin)
            )
        if end is None:
            raise exceptions.InvalidRange(
                "range_end must be an integer; got {0!r}".format(range_end)
            )
        range_begin, range_end = begin, end
        if range_begin < 1:
            raise exceptions.InvalidRange(
                "range_begin must be at least 1; got {0!r}".format(range_begin)
            )
        if range_end < range_begin:
            raise exceptions.InvalidRange(
                "range_end must be greater than or equal to range_begin; "
                "got {0!r} and {1!r}".format(range_begin, range_end)
            )
        if range_end - range_begin + 1 > MAX_RANGE_SIZE:
            raise exceptions.InvalidRange(
                "range must contain at most {0} results; got {1!r}-{2!r}".format(
                    MAX_RANGE_SIZE, range_begin, range_end
                )
            )
        return range_begin, range_end

    def number_output_format(self, output_format):
        """Validate a number-service output format."""
        if output_format not in INPUT_FORMATS:
            raise exceptions.InvalidNumberConversion(
                "output_format must be one of {0}; got {1!r}".format(
                    self._format_allowed(INPUT_FORMATS), output_format
                )
            )

    def number_conversion(self, document, output_format):
        """Validate a number-service conversion."""
        self.number_input(document)
        self.number_output_format(output_format)
        input_format = self.input_format_name(document)
        if output_format not in NUMBER_CONVERSIONS[input_format]:
            raise exceptions.InvalidNumberConversion(
                "Cannot convert from {0} to {1}".format(
                    input_format, output_format
                )
            )


# Shared, stateless validator instance used by Client.
VALIDATOR = Validator()


def _is_empty_sequence(constituents):
    """Return True for an empty list or tuple, which adds no constituents."""
    return isinstance(constituents, (list, tuple)) and not constituents

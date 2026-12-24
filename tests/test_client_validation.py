import pytest

from epo_ops.api import Client
from epo_ops.exceptions import (
    InvalidConstituent,
    InvalidEndpoint,
    InvalidInput,
    InvalidNumberConversion,
    InvalidRange,
    InvalidReferenceType,
    MissingRequiredValue,
)
from epo_ops.models import Docdb, Epodoc, Original

DOCDB = Docdb("1000000", "EP", "A1")
DOCDB_SECOND = Docdb("1000001", "EP", "A1")
DOCDB_ONE_ITEM = Docdb([("1000000", "EP", "A1")])
DOCDB_MULTIPLE = Docdb([("1000000", "EP", "A1"), ("1000001", "EP", "A1")])
EPODOC = Epodoc("EP1000000")
ORIGINAL = Original("2006-147056", country_code="JP", kind_code="A")
IMAGE_PATH = "published-data/images/EP/1000000/A1/fullimage"


class Indexable:
    """Test double implementing only __index__."""

    def __init__(self, value):
        self.value = value

    def __index__(self):
        return self.value


def unexpected_request(*args, **kwargs):
    raise AssertionError("a request was made before validation failed")


@pytest.fixture
def client(monkeypatch):
    client = Client("key", "secret")
    monkeypatch.setattr(client, "_make_request", unexpected_request)
    return client


@pytest.mark.parametrize(
    "call",
    [
        lambda client: client.family("bogus", DOCDB),
        lambda client: client.legal("bogus", DOCDB),
        lambda client: client.number("bogus", ORIGINAL, "docdb"),
        lambda client: client.published_data("bogus", DOCDB),
        lambda client: client.register("bogus", EPODOC),
    ],
)
def test_invalid_reference_type(client, call):
    with pytest.raises(
        InvalidReferenceType, match="reference_type must be one of"
    ):
        call(client)


@pytest.mark.parametrize(
    "call",
    [
        lambda client: client.family("publication", ORIGINAL),
        lambda client: client.legal("publication", ORIGINAL),
        lambda client: client.published_data("publication", ORIGINAL),
        lambda client: client.register("publication", ORIGINAL),
    ],
)
def test_original_input_is_rejected_except_for_number(client, call):
    with pytest.raises(InvalidInput, match="does not support Original input"):
        call(client)


@pytest.mark.parametrize(
    "call",
    [
        lambda client: client.family("publication", None),
        lambda client: client.legal("publication", None),
        lambda client: client.number("application", None, "docdb"),
        lambda client: client.published_data("publication", None),
        lambda client: client.published_data("publication", [None]),
        lambda client: client.register("publication", None),
    ],
)
def test_input_is_required(client, call):
    with pytest.raises(MissingRequiredValue, match="input is required"):
        call(client)


@pytest.mark.parametrize("number_input", [DOCDB, EPODOC])
def test_family_and_legal_accept_docdb_and_epodoc(
    recording_client, number_input
):
    client, calls = recording_client
    format_name = number_input.__class__.__name__.lower()

    client.family("publication", number_input)
    client.legal("publication", number_input)

    assert "/family/publication/{0}/".format(format_name) in calls[0][0]
    assert calls[1][0].endswith("/legal/publication/{0}".format(format_name))


@pytest.mark.parametrize("number_input", [EPODOC, [DOCDB, DOCDB_SECOND]])
def test_published_data_accepts_epodoc_and_bulk(recording_client, number_input):
    client, calls = recording_client
    first = number_input[0] if isinstance(number_input, list) else number_input
    format_name = first.__class__.__name__.lower()

    client.published_data("publication", number_input)

    assert calls[0][0].endswith(
        "/published-data/publication/{0}/biblio".format(format_name)
    )


def test_published_data_rejects_mixed_bulk_formats(client):
    with pytest.raises(InvalidInput, match="single format"):
        client.published_data("publication", [DOCDB, EPODOC])


@pytest.mark.parametrize(
    "call",
    [
        lambda client: client.family("publication", DOCDB_MULTIPLE),
        lambda client: client.legal("publication", DOCDB_MULTIPLE),
        lambda client: client.number("publication", DOCDB_MULTIPLE, "epodoc"),
    ],
)
def test_single_document_services_reject_multiple_document_docdb(client, call):
    with pytest.raises(
        InvalidInput, match="accepts a single document; got a Docdb with 2"
    ):
        call(client)


@pytest.mark.parametrize("documents", [[EPODOC], [EPODOC, EPODOC]])
@pytest.mark.parametrize(
    "call",
    [
        lambda client, docs: client.family("publication", docs),
        lambda client, docs: client.legal("publication", docs),
        lambda client, docs: client.number("publication", docs, "original"),
        lambda client, docs: client.register("publication", docs),
    ],
)
def test_single_document_services_reject_a_list(client, call, documents):
    with pytest.raises(InvalidInput, match="input; got list"):
        call(client, documents)


@pytest.mark.parametrize(
    "call",
    [
        lambda client, doc: client.family("publication", doc),
        lambda client, doc: client.legal("publication", doc),
        lambda client, doc: client.number("publication", doc, "epodoc"),
    ],
)
def test_single_document_services_accept_one_item_docdb(recording_client, call):
    client, calls = recording_client

    call(client, DOCDB_ONE_ITEM)
    call(client, DOCDB)

    one_item_call, plain_call = calls
    assert one_item_call == plain_call


def test_published_data_accepts_bulk_input_at_the_limit(recording_client):
    client, calls = recording_client

    client.published_data("publication", [DOCDB] * 100)

    assert len(calls) == 1


@pytest.mark.parametrize(
    "number_input",
    [
        [DOCDB] * 101,
        Docdb([("1000000", "EP", "A1")] * 101),
        [DOCDB_MULTIPLE] * 51,
    ],
)
def test_published_data_rejects_oversized_bulk_input(client, number_input):
    with pytest.raises(InvalidInput, match="at most 100 documents; got 10[12]"):
        client.published_data("publication", number_input)


def test_register_requires_epodoc(client):
    with pytest.raises(InvalidInput, match="requires Epodoc input"):
        client.register("publication", DOCDB)


def test_number_rejects_unknown_input(client):
    with pytest.raises(
        InvalidInput, match="requires Original, Docdb or Epodoc input"
    ):
        client.number("publication", "EP1000000", "docdb")


def test_family_rejects_unknown_input(client):
    with pytest.raises(InvalidInput, match="requires Docdb or Epodoc input"):
        client.family("publication", object())


def test_published_data_rejects_empty_bulk_input(client):
    with pytest.raises(InvalidInput, match="input must not be empty"):
        client.published_data("publication", [])


@pytest.mark.parametrize(
    "endpoint",
    [
        "abstract",
        "biblio",
        "claims",
        "description",
        "equivalents",
        "full-cycle",
        "fulltext",
        "images",
    ],
)
def test_published_data_accepts_valid_endpoints(recording_client, endpoint):
    client, calls = recording_client

    client.published_data("publication", DOCDB, endpoint=endpoint)

    assert calls[0][0].endswith(
        "/published-data/publication/docdb/{0}".format(endpoint)
    )


def test_published_data_rejects_invalid_endpoint(client):
    with pytest.raises(InvalidEndpoint, match="endpoint must be one of"):
        client.published_data("publication", DOCDB, endpoint="not-an-endpoint")


@pytest.mark.parametrize("constituent", ["claims", "description", "fulltext"])
def test_published_data_rejects_endpoint_as_constituent(client, constituent):
    with pytest.raises(
        InvalidConstituent, match="is an endpoint, not a constituent"
    ) as excinfo:
        client.published_data("publication", DOCDB, constituents=[constituent])

    assert "endpoint={0!r}".format(constituent) in str(excinfo.value)


def test_published_data_skips_endpoint_hint_for_current_endpoint(client):
    with pytest.raises(
        InvalidConstituent, match="does not support constituent 'equivalents'"
    ) as excinfo:
        client.published_data(
            "publication",
            DOCDB,
            endpoint="equivalents",
            constituents=["equivalents"],
        )

    assert "is an endpoint, not a constituent" not in str(excinfo.value)


def family_with(client, constituent):
    return client.family("publication", DOCDB, constituents=[constituent])


def search_with(client, constituent):
    return client.published_data_search(
        "applicant=IBM", constituents=[constituent]
    )


def register_with(client, constituent):
    return client.register("publication", EPODOC, constituents=[constituent])


@pytest.mark.parametrize(
    ("call", "constituent"),
    [
        (family_with, "description"),
        (family_with, "events"),
        (search_with, "images"),
        (register_with, "claims"),
        (register_with, "legal"),
    ],
)
def test_endpoint_hint_only_for_published_data(client, call, constituent):
    with pytest.raises(
        InvalidConstituent,
        match="does not support constituent {0!r}".format(constituent),
    ) as excinfo:
        call(client, constituent)

    assert "is an endpoint, not a constituent" not in str(excinfo.value)


@pytest.mark.parametrize(
    "invalid_constituents", ["biblio", {"biblio": True}, {"biblio"}, 42]
)
def test_constituents_must_be_a_list(client, invalid_constituents):
    with pytest.raises(InvalidConstituent, match="must be a list of strings"):
        client.published_data(
            "publication", DOCDB, constituents=invalid_constituents
        )


def test_single_string_constituent_suggests_a_list(client):
    with pytest.raises(InvalidConstituent) as excinfo:
        client.published_data("publication", DOCDB, constituents="biblio")

    assert "did you mean constituents=['biblio']?" in str(excinfo.value)


@pytest.mark.parametrize("constituents", ["", "foo", "biblio,abstract"])
def test_unsupported_string_constituent_gets_no_suggestion(
    client, constituents
):
    with pytest.raises(
        InvalidConstituent, match="must be a list of strings"
    ) as excinfo:
        client.published_data("publication", DOCDB, constituents=constituents)

    assert "got {0!r}".format(constituents) in str(excinfo.value)
    assert "did you mean" not in str(excinfo.value)


def test_constituents_must_be_strings(client):
    with pytest.raises(
        InvalidConstituent, match="each constituent must be a string"
    ):
        client.published_data("publication", DOCDB, constituents=[None])


@pytest.mark.parametrize(
    "endpoint",
    ["abstract", "claims", "description", "fulltext", "images"],
)
def test_constituents_only_allowed_for_biblio_and_equivalents(client, endpoint):
    with pytest.raises(
        InvalidConstituent,
        match="only supported for the 'biblio' and 'equivalents'",
    ):
        client.published_data(
            "publication",
            DOCDB,
            endpoint=endpoint,
            constituents=["biblio"],
        )


@pytest.mark.parametrize("constituents", [["description"], "description", ""])
def test_endpoint_without_constituents_wins_over_endpoint_hint(
    client, constituents
):
    with pytest.raises(
        InvalidConstituent,
        match="only supported for the 'biblio' and 'equivalents'",
    ):
        client.published_data(
            "publication",
            DOCDB,
            endpoint="description",
            constituents=constituents,
        )


@pytest.mark.parametrize("constituents", [[], ()])
def test_empty_constituents_allowed_for_any_endpoint(
    recording_client, constituents
):
    client, calls = recording_client

    client.published_data(
        "publication",
        DOCDB,
        endpoint="description",
        constituents=constituents,
    )

    assert calls[0][0].endswith("/published-data/publication/docdb/description")


@pytest.mark.parametrize(
    ("endpoint", "constituents"),
    [
        ("biblio", ["abstract", "biblio", "full-cycle", "images"]),
        ("equivalents", ["abstract", "biblio", "full-cycle", "images"]),
    ],
)
def test_published_data_accepts_valid_constituents(
    recording_client, endpoint, constituents
):
    client, calls = recording_client

    client.published_data(
        "publication",
        DOCDB,
        endpoint=endpoint,
        constituents=constituents,
    )

    expected = "/published-data/publication/docdb/{0}/{1}".format(
        endpoint, ",".join(constituents)
    )
    assert calls[0][0].endswith(expected)


def test_published_data_none_endpoint_defaults_to_biblio(recording_client):
    client, calls = recording_client

    client.published_data("publication", DOCDB, endpoint=None)
    client.published_data(
        "publication", DOCDB, endpoint=None, constituents=["abstract"]
    )

    assert calls[0][0].endswith("/published-data/publication/docdb/biblio")
    assert calls[1][0].endswith(
        "/published-data/publication/docdb/biblio/abstract"
    )


def test_family_accepts_valid_constituents(recording_client):
    client, calls = recording_client

    client.family("publication", DOCDB, constituents=["biblio", "legal"])

    assert calls[0][0].endswith("/biblio,legal")


def test_published_data_search_accepts_valid_constituents(recording_client):
    client, calls = recording_client

    client.published_data_search(
        "applicant=IBM",
        constituents=["abstract", "biblio", "full-cycle"],
    )

    assert calls[0][0].endswith(
        "/published-data/search/abstract,biblio,full-cycle"
    )


def test_register_accepts_valid_constituents(recording_client):
    client, calls = recording_client

    client.register(
        "publication",
        EPODOC,
        constituents=["biblio", "events", "procedural-steps", "upp"],
    )

    assert calls[0][0].endswith(
        "/register/publication/epodoc/biblio,events,procedural-steps,upp"
    )


@pytest.mark.parametrize("cql", ["", "   ", None])
def test_search_requires_cql(client, cql):
    with pytest.raises(
        MissingRequiredValue, match="cql must be a non-empty string"
    ):
        client.published_data_search(cql)

    with pytest.raises(
        MissingRequiredValue, match="cql must be a non-empty string"
    ):
        client.register_search(cql)


def test_search_reports_rejected_cql(client):
    with pytest.raises(MissingRequiredValue, match="got b'ti=x'"):
        client.published_data_search(b"ti=x")


@pytest.mark.parametrize(
    ("begin", "end"),
    [(0, 25), (5, 4), (1, 101), (1.5, 25), (1, "25"), (True, 25)],
)
def test_search_rejects_invalid_range(client, begin, end):
    with pytest.raises(InvalidRange):
        client.published_data_search("applicant=IBM", begin, end)

    with pytest.raises(InvalidRange):
        client.register_search("applicant=IBM", begin, end)


@pytest.mark.parametrize(("begin", "end"), [(1, 100), (50, 60), (101, 110)])
def test_search_accepts_valid_range(recording_client, begin, end):
    client, calls = recording_client

    range_value = "{0}-{1}".format(begin, end)

    client.published_data_search("applicant=IBM", begin, end)
    client.register_search("applicant=IBM", begin, end)

    assert calls[0][0].endswith("/published-data/search")
    assert calls[0][2][0] == {"X-OPS-Range": range_value}
    assert calls[1][0].endswith("/register/search")
    assert calls[1][2][0] == {"Range": range_value}


def test_search_accepts_integer_like_range(recording_client):
    client, calls = recording_client

    client.published_data_search("applicant=IBM", Indexable(1), Indexable(100))
    client.register_search("applicant=IBM", Indexable(50), Indexable(60))

    assert calls[0][0].endswith("/published-data/search")
    assert calls[0][2][0] == {"X-OPS-Range": "1-100"}
    assert calls[1][0].endswith("/register/search")
    assert calls[1][2][0] == {"Range": "50-60"}


@pytest.mark.parametrize("image_path", ["", "   ", None])
def test_image_requires_path(client, image_path):
    with pytest.raises(
        MissingRequiredValue, match="path must be a non-empty string"
    ):
        client.image(image_path)


@pytest.mark.parametrize("page", [0, -1, True, 1.5, "1"])
def test_image_rejects_invalid_range(client, page):
    with pytest.raises(InvalidRange, match="range must be a positive integer"):
        client.image(IMAGE_PATH, page)


@pytest.mark.parametrize(("page", "expected"), [(2, 2), (Indexable(3), 3)])
def test_image_accepts_valid_request(recording_client, page, expected):
    client, calls = recording_client

    client.image(IMAGE_PATH, page)

    url, data, args, kwargs = calls[0]
    assert args == ()
    assert url.endswith("/published-data/images")
    assert data == "EP/1000000/A1/fullimage"
    assert kwargs["params"] == {"Range": expected}


@pytest.mark.parametrize("output_format", ["foo", "", None, "Docdb"])
def test_number_rejects_invalid_output_format(client, output_format):
    with pytest.raises(
        InvalidNumberConversion, match="output_format must be one of"
    ):
        client.number("application", ORIGINAL, output_format)


@pytest.mark.parametrize(
    ("number_input", "output_format"),
    [
        (DOCDB, "docdb"),
        (EPODOC, "docdb"),
        (EPODOC, "epodoc"),
        (ORIGINAL, "original"),
    ],
)
def test_number_rejects_invalid_conversion(client, number_input, output_format):
    with pytest.raises(
        InvalidNumberConversion,
        match="Cannot convert from {0} to {1}".format(
            number_input.__class__.__name__.lower(), output_format
        ),
    ):
        client.number("application", number_input, output_format)


@pytest.mark.parametrize(
    ("number_input", "output_format"),
    [
        (ORIGINAL, "docdb"),
        (ORIGINAL, "epodoc"),
        (DOCDB, "original"),
        (DOCDB, "epodoc"),
        (EPODOC, "original"),
    ],
)
def test_number_accepts_valid_conversions(
    recording_client, number_input, output_format
):
    client, calls = recording_client

    client.number("application", number_input, output_format)

    assert calls[0][0].endswith(
        "/number-service/application/{0}/{1}".format(
            number_input.__class__.__name__.lower(), output_format
        )
    )

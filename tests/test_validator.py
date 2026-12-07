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
from epo_ops.validator import Validator

DOCDB = Docdb("1000000", "EP", "A1")
EPODOC = Epodoc("EP1000000")
ORIGINAL = Original("2006-147056", country_code="JP", kind_code="A")
IMAGE_PATH = "published-data/images/EP/1000000/A1/fullimage"


def unexpected_request(*args, **kwargs):
    raise AssertionError("a request was made before validation failed")


@pytest.fixture
def validator():
    return Validator()


@pytest.fixture
def client(monkeypatch):
    client = Client("key", "secret")
    monkeypatch.setattr(client, "_make_request", unexpected_request)
    return client


@pytest.fixture
def recording_client(monkeypatch):
    client = Client("key", "secret")
    calls = []

    def record_request(url, data, *args, **kwargs):
        calls.append((url, data, args, kwargs))
        return object()

    monkeypatch.setattr(client, "_make_request", record_request)
    return client, calls


def test_input_format_name_falls_back_to_class_name(validator):
    class CustomInput:
        pass

    assert validator.input_format_name(CustomInput()) == "custominput"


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


def test_number_accepts_original_input(recording_client):
    client, calls = recording_client

    client.number("application", ORIGINAL, "docdb")

    assert calls[0][0].endswith("/number-service/application/original/docdb")


@pytest.mark.parametrize("number_input", [DOCDB, EPODOC])
def test_family_and_legal_accept_docdb_and_epodoc(
    recording_client, number_input
):
    client, calls = recording_client

    client.family("publication", number_input)
    client.legal("publication", number_input)

    assert len(calls) == 2


@pytest.mark.parametrize("number_input", [DOCDB, EPODOC, [DOCDB, EPODOC]])
def test_published_data_accepts_docdb_epodoc_and_bulk(
    recording_client, number_input
):
    client, calls = recording_client

    client.published_data("publication", number_input)

    assert len(calls) == 1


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


def test_published_data_rejects_constituent_as_endpoint(client):
    with pytest.raises(
        InvalidEndpoint, match="is a constituent, not an endpoint"
    ):
        client.published_data("publication", DOCDB, endpoint="full-cycle")


@pytest.mark.parametrize("constituent", ["claims", "description", "fulltext"])
def test_published_data_rejects_endpoint_as_constituent(client, constituent):
    with pytest.raises(
        InvalidConstituent, match="is an endpoint, not a constituent"
    ):
        client.published_data("publication", DOCDB, constituents=[constituent])


def test_description_constituent_error_suggests_endpoint(client):
    with pytest.raises(InvalidConstituent) as excinfo:
        client.published_data(
            "publication", DOCDB, constituents=["description"]
        )

    assert "endpoint='description'" in str(excinfo.value)


def test_family_rejects_unknown_constituent(client):
    with pytest.raises(
        InvalidConstituent, match="does not support constituent 'events'"
    ):
        client.family("publication", DOCDB, constituents=["events"])


def test_register_rejects_unknown_constituent(client):
    with pytest.raises(
        InvalidConstituent, match="does not support constituent 'legal'"
    ):
        client.register("publication", EPODOC, constituents=["legal"])


@pytest.mark.parametrize(
    "invalid_constituents", ["biblio", {"biblio": True}, 42]
)
def test_constituents_must_be_a_list(client, invalid_constituents):
    with pytest.raises(InvalidConstituent, match="must be a list of strings"):
        client.published_data(
            "publication", DOCDB, constituents=invalid_constituents
        )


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


@pytest.mark.parametrize(
    ("endpoint", "constituents"),
    [
        ("biblio", ["abstract", "biblio", "full-cycle", "images"]),
        ("equivalents", ["abstract", "biblio", "full-cycle", "images"]),
        (None, ["biblio"]),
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

    assert len(calls) == 1


def test_family_accepts_valid_constituents(recording_client):
    client, calls = recording_client

    client.family("publication", DOCDB, constituents=["biblio", "legal"])

    assert len(calls) == 1


def test_family_warns_when_endpoint_is_provided(recording_client):
    client, calls = recording_client

    with pytest.warns(DeprecationWarning, match="endpoint"):
        client.family("publication", DOCDB, endpoint="legal")

    assert len(calls) == 1


def test_published_data_search_accepts_valid_constituents(recording_client):
    client, calls = recording_client

    client.published_data_search(
        "applicant=IBM",
        constituents=["abstract", "biblio", "full-cycle"],
    )

    assert len(calls) == 1


def test_register_accepts_valid_constituents(recording_client):
    client, calls = recording_client

    client.register(
        "publication",
        EPODOC,
        constituents=["biblio", "events", "procedural-steps", "upp"],
    )

    assert len(calls) == 1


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

    client.published_data_search("applicant=IBM", begin, end)
    client.register_search("applicant=IBM", begin, end)

    assert len(calls) == 2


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


def test_image_accepts_valid_request(recording_client):
    client, calls = recording_client

    client.image(IMAGE_PATH, 2)

    url, data, args, kwargs = calls[0]
    assert args == ()
    assert url.endswith("/published-data/images")
    assert data == "EP/1000000/A1/fullimage"
    assert kwargs["params"] == {"Range": 2}


@pytest.mark.parametrize("output_format", ["foo", "", None, "Docdb"])
def test_number_rejects_invalid_output_format(client, output_format):
    with pytest.raises(
        InvalidNumberConversion, match="output_format must be one of"
    ):
        client.number("application", ORIGINAL, output_format)


def test_number_rejects_invalid_conversion(client):
    with pytest.raises(
        InvalidNumberConversion,
        match="Cannot convert from docdb to docdb",
    ):
        client.number("application", DOCDB, "docdb")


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

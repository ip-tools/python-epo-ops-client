import json

import pytest
from pytest import raises

from epo_ops.exceptions import InvalidDate, MissingRequiredValue
from epo_ops.models import AccessToken, Docdb, Epodoc, Original


class Response(object):
    def __init__(self, data):
        self.content = json.dumps(data)

    def json(self):
        return json.loads(self.content)


@pytest.fixture
def immediately_expired_response():
    return Response({"access_token": "", "expires_in": "0"})


@pytest.fixture
def response():
    return Response({"access_token": "", "expires_in": "1200"})


def test_original_required():
    with raises(MissingRequiredValue):
        Original("")


def test_docdb_required():
    with raises(MissingRequiredValue):
        Docdb("123", None, None)
    with raises(MissingRequiredValue):
        Docdb("123", "345", "")
    with raises(MissingRequiredValue):
        Docdb("", None, None)


def test_epodoc_required():
    with raises(MissingRequiredValue):
        Epodoc("")


def test_invalid_date():
    with raises(InvalidDate):
        Original("123", date="20141505")


def test_full_original_as_api_input():
    params = ["US08/921,321", "CC", "B2", "20140122"]
    expected = "(CC).(US08/921%2C321).(B2).(20140122)"
    assert Original(*params).as_api_input() == expected

    params = ["US08/921,321"]
    expected = "(US08/921%2C321)"
    assert Original(*params).as_api_input() == expected

    params = ["US08/921,321", None, "B2", "20140122"]
    expected = "(US08/921%2C321).(B2).(20140122)"
    assert Original(*params).as_api_input() == expected


def test_docdb_as_api_input():
    params = ["US08/921,321", "CC", "B2", "20140122"]
    expected = "(CC).(US08/921%2C321).(B2).(20140122)"
    assert Docdb(*params).as_api_input() == expected


@pytest.mark.parametrize(
    "make_input",
    [
        pytest.param(lambda data_points: data_points, id="tuples"),
        pytest.param(
            lambda data_points: [
                Docdb(*data_point) for data_point in data_points
            ],
            id="docdb-instances",
        ),
    ],
)
def test_docdb_multiple_as_api_input(make_input):
    data_points = [
        ("US08/921,321", "CC", "B2", "20140122"),
        ("1000000", "EP", "A1"),
    ]
    expected = "(CC).(US08/921%2C321).(B2).(20140122)\n(EP).(1000000).(A1)"
    assert Docdb(make_input(data_points)).as_api_input() == expected


def test_docdb_multiple_as_api_input_from_generator():
    data_points = (
        data_point
        for data_point in [
            ("1000000", "EP", "A1"),
            ("1000001", "EP", "A1"),
        ]
    )
    expected = "(EP).(1000000).(A1)\n(EP).(1000001).(A1)"
    assert Docdb(data_points).as_api_input() == expected


def test_docdb_multiple_as_api_input_mixed_forms():
    data_points = [
        Docdb("1000000", "EP", "A1"),
        ("1000001", "EP", "A1"),
    ]
    expected = "(EP).(1000000).(A1)\n(EP).(1000001).(A1)"
    assert Docdb(data_points).as_api_input() == expected


def test_docdb_single_document_attributes():
    docdb = Docdb("1000000", "EP", "A1")
    assert docdb.data_points is None
    assert docdb.number == "1000000"
    assert docdb.country_code == "EP"
    assert docdb.kind_code == "A1"
    assert docdb.date == ""


def test_docdb_multiple_document_attributes():
    docdb = Docdb([("1000000", "EP", "A1")])
    assert docdb.data_points is not None
    assert docdb.number is None
    assert docdb.country_code is None
    assert docdb.kind_code is None
    assert docdb.date is None


@pytest.mark.parametrize(
    "empty_collection",
    [
        pytest.param([], id="list"),
        pytest.param((), id="tuple"),
        pytest.param(iter(()), id="generator"),
    ],
)
def test_docdb_multiple_required(empty_collection):
    with raises(
        MissingRequiredValue, match="at least one document is required"
    ):
        Docdb(empty_collection)


@pytest.mark.parametrize(
    "kwargs",
    [
        pytest.param({"country_code": "EP"}, id="country-code"),
        pytest.param({"kind_code": "A1"}, id="kind-code"),
        pytest.param({"date": "20200101"}, id="date"),
    ],
)
def test_docdb_multiple_rejects_single_document_arguments(kwargs):
    with raises(
        TypeError,
        match="are not supported when passing multiple documents",
    ):
        Docdb([("1000000", "EP", "A1")], **kwargs)


def test_docdb_single_document_requires_separate_arguments():
    with raises(TypeError, match="Data point 0 .*got str"):
        Docdb(("1000000", "EP", "A1"))


def test_docdb_multiple_invalid_data_point():
    with raises(TypeError, match="Data point 0 .*got str"):
        Docdb(["1000000"])


@pytest.mark.parametrize(
    "data_point",
    [
        pytest.param(("1000000",), id="one-value"),
        pytest.param(("1000000", "EP"), id="two-values"),
        pytest.param(
            ("1000000", "EP", "A1", "20200101", "extra"),
            id="five-values",
        ),
    ],
)
def test_docdb_multiple_invalid_data_point_length(data_point):
    with raises(
        TypeError,
        match="Data point 0 must contain 3 or 4 values; got {0}".format(
            len(data_point)
        ),
    ):
        Docdb([data_point])


@pytest.mark.parametrize(
    "data_point, exception, message",
    [
        pytest.param(
            ("", "EP", "A1"),
            MissingRequiredValue,
            "Data point 1: number, country_code, and kind_code must be present",
            id="missing-value",
        ),
        pytest.param(
            ("1000001", "EP", "A1", "2020"),
            InvalidDate,
            "Data point 1: 2020 is not a valid YYYYMMDD date",
            id="invalid-date",
        ),
    ],
)
def test_docdb_multiple_field_errors_name_data_point(
    data_point, exception, message
):
    with raises(exception, match=message):
        Docdb([("1000000", "EP", "A1"), data_point])


def test_docdb_multiple_rejects_nested_multiple_docdb():
    nested = Docdb([("1000000", "EP", "A1")])
    with raises(
        TypeError,
        match="Data point 0 is already a multiple-document Docdb",
    ):
        Docdb([nested, ("1000001", "EP", "A1")])


def test_epodoc_as_api_input():
    params = ["US08/921,321", "B2", "20140122"]
    assert Epodoc(*params).as_api_input() == "(US08/921%2C321).(B2).(20140122)"

    params = ["US08/921,321", "", "20140122"]
    assert Epodoc(*params).as_api_input() == "(US08/921%2C321).(20140122)"


def test_access_token_is_expired(immediately_expired_response):
    token = AccessToken(immediately_expired_response)
    assert token.is_expired is True


def test_access_token_is_not_expired(response):
    token = AccessToken(response)
    assert token.is_expired is False

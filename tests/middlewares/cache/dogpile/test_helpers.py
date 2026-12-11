from epo_ops.middlewares.cache.dogpile.helpers import (
    kwarg_accept_header_handler,
    kwarg_params_handler,
    kwarg_range_header_handler,
)


def test_kwarg_range_header_handler():
    assert kwarg_range_header_handler(x=1) == ""
    assert kwarg_range_header_handler(headers={"a": 1}) == ""
    assert kwarg_range_header_handler(headers={"X-OPS-Range": 1}) == (
        "headers.X-OPS-Range=1"
    )


def test_kwarg_range_header_handler_is_order_independent():
    headers = {"X-OPS-Range": "1-25", "Range": 2}
    expected = "headers.Range=2|headers.X-OPS-Range=1-25"
    assert kwarg_range_header_handler(headers=headers) == expected


def test_kwarg_accept_header_handler():
    assert kwarg_accept_header_handler(x=1) == ""
    assert kwarg_accept_header_handler(headers={"Range": 1}) == ""
    assert kwarg_accept_header_handler(
        headers={"Accept": "application/pdf"}
    ) == ("headers.Accept=application/pdf")


def test_kwarg_params_handler():
    assert kwarg_params_handler(x=1) == ""
    assert kwarg_params_handler(params=None) == ""
    assert kwarg_params_handler(params={}) == ""
    assert kwarg_params_handler(params={"Range": 2}) == "params.Range=2"
    assert kwarg_params_handler(params="(EP).(1000000)") == (
        "params.(EP).(1000000)"
    )
    assert kwarg_params_handler(params=b"Range=2") == "params.b'Range=2'"
    assert kwarg_params_handler(params={"b": 1, "a": 2}) == (
        kwarg_params_handler(params={"a": 2, "b": 1})
    )

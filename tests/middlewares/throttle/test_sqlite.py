from datetime import timedelta
from itertools import product

import pytest
from requests.structures import CaseInsensitiveDict

from epo_ops.middlewares.throttle.storages import SQLite
from epo_ops.middlewares.throttle.storages.sqlite import format_timestamp
from epo_ops.utils import now

from .helpers.sqlite_helpers import single_value_query, table_count


# Helpers
def single_col_query(storage, col):
    sql = "SELECT {0} FROM throttle_history LIMIT 1".format(col)
    return single_value_query(storage, sql)


def assert_block_remaining(storage, service, seconds):
    """Check a block's remaining delay, allowing 5 seconds of test run time."""
    assert seconds - 5 < storage.delay_for(service) <= seconds


# Tests
def test_columns_generation(cols):
    for service, field in product(
        SQLite.SERVICES, ("status", "limit", "retry_after")
    ):
        assert "{0}_{1}".format(service, field) in cols


def test_columns_generation_with_types(storage):
    cols = storage.service_columns(True)
    for service, field in product(
        SQLite.SERVICES, ("status text", "limit integer", "retry_after integer")
    ):
        assert "{0}_{1}".format(service, field) in cols


def test_table_creation(storage, cols):
    for _i in range(10):  # Prepare as many times as we want!
        storage.prepare()
    with storage.db:
        c = storage.db.execute("SELECT * FROM throttle_history")
    db_cols = list(zip(*c.description))[0]
    expected = list(cols) + ["timestamp", "system_status"]
    assert sorted(db_cols) == sorted(expected)


def test_sqlite_timestamp_conversion(storage):
    dt = now()
    sql = "INSERT INTO throttle_history(timestamp) VALUES (?)"
    with storage.db:
        storage.db.execute(sql, (format_timestamp(dt),))
    assert single_col_query(storage, "timestamp") == dt


def test_prune(storage, expired_timestamps, valid_timestamps):
    timestamps = expired_timestamps + valid_timestamps
    sql = "INSERT INTO throttle_history(timestamp) VALUES (?)"
    storage.db.executemany(sql, zip(timestamps))

    assert table_count(storage) == len(timestamps)
    storage.prune()
    assert table_count(storage) == len(valid_timestamps)


@pytest.mark.usefixtures("generate_sample_throttle_snapshot_reprs")
def test_parse_throttle_header(storage, throttle_snapshot):
    header = throttle_snapshot.as_header()
    expected = throttle_snapshot.as_dict()
    assert storage.parse_throttle(header) == expected


def test_update_with_header(
    storage, header, throttle_snapshot, retry_after_value
):
    start = now()
    storage.update(header)
    assert table_count(storage) == 1
    assert now() > single_col_query(storage, "timestamp") > start
    assert single_col_query(storage, "system_status") == (
        throttle_snapshot.system_status
    )
    for s in throttle_snapshot.service_statuses:
        for service, (col, val) in product(
            [s.service], zip(("status", "limit"), (s.status, s.limit))
        ):
            col = "{0}_{1}".format(service, col)
            assert single_col_query(storage, col) == val

        if s.status.lower() == "black":
            col = "{0}_retry_after".format(s.service)
            assert single_col_query(storage, col) == retry_after_value


# Python 3.12 and later warn when sqlite3 converts a datetime itself.
@pytest.mark.filterwarnings("error::DeprecationWarning")
def test_update_avoids_deprecated_datetime_adapter(storage, header):
    storage.update(header)
    assert table_count(storage) == 1


def test_delay_no_history(storage):
    assert table_count(storage) == 0
    for s in SQLite.SERVICES:
        assert storage.delay_for(s) == 0


def test_delay_expired_history(expired_throttle_history):
    storage = expired_throttle_history
    for s in SQLite.SERVICES:
        assert storage.delay_for(s) == 0
    assert table_count(storage) == 0


def test_delay(throttle_history):
    storage = throttle_history["storage"]
    expected = throttle_history["expected"]
    assert_block_remaining(storage, "search", expected.pop("search"))
    for k, v in expected.items():
        # We round to account for db operation time
        assert round(storage.delay_for(k), 0) == round(v, 0)
    assert table_count(storage) == 5


def black_search_header(retry_ms):
    services = ", ".join(
        "{0}=green:1000".format(s) for s in SQLite.SERVICES if s != "search"
    )
    control = "busy (search=black:0, {0})".format(services)
    return CaseInsensitiveDict(
        {"X-Throttling-Control": control, "Retry-After": retry_ms}
    )


def age_snapshots(storage, minutes, search_retry_after=None):
    """Backdate all snapshots, or only those with the given search retry."""
    sql = "UPDATE throttle_history SET timestamp=?"
    params = [now() - timedelta(minutes=minutes)]
    if search_retry_after is not None:
        sql += " WHERE search_retry_after=?"
        params.append(search_retry_after)
    with storage.db:
        storage.db.execute(sql, params)


def test_prune_drops_snapshot_with_ended_block(storage):
    storage.update(black_search_header(5 * 60 * 1000))
    age_snapshots(storage, 6)
    storage.prune()
    assert table_count(storage) == 0


def test_delay_honours_block_longer_than_one_minute(storage):
    # OPS blocked search for 5 minutes, 2 minutes ago: 3 minutes remain.
    storage.update(black_search_header(5 * 60 * 1000))
    age_snapshots(storage, 2)
    assert_block_remaining(storage, "search", 3 * 60)
    # The stale snapshot kept for the search block does not apply to images.
    assert storage.delay_for("images") == 0


def test_delay_follows_latest_ending_block(storage):
    # Ends now, stored first.
    storage.update(black_search_header(10 * 1000))
    age_snapshots(storage, 10 / 60, search_retry_after=10 * 1000)
    # Ends in 30 seconds, stored second.
    storage.update(black_search_header(60 * 1000))
    age_snapshots(storage, 30 / 60, search_retry_after=60 * 1000)
    assert_block_remaining(storage, "search", 30)


def test_delay_ignores_stale_limits_of_unblocked_services(storage):
    # A search block keeps a 5-minute-old snapshot, whose images limit of 5
    # must not outweigh a fresh limit of 200.
    stale = "busy (images=yellow:5, inpadoc=green:60, other=green:1000, "
    stale += "retrieval=green:200, search=black:0)"
    storage.update(
        CaseInsensitiveDict(
            {"X-Throttling-Control": stale, "Retry-After": 60 * 60 * 1000}
        )
    )
    age_snapshots(storage, 5)
    fresh = "idle (images=green:200, inpadoc=green:60, other=green:1000, "
    fresh += "retrieval=green:200, search=green:15)"
    storage.update(CaseInsensitiveDict({"X-Throttling-Control": fresh}))

    assert table_count(storage) == 2
    assert storage.delay_for("images") == 60.0 / 200


def test_delay_active_block_outranks_newer_green_status(storage):
    # OPS servers do not share throttle state, so a green status from one does
    # not prove that a block reported by another has ended.
    storage.update(black_search_header(60 * 60 * 1000))
    age_snapshots(storage, 5)
    fresh = "idle (images=green:200, inpadoc=green:60, other=green:1000, "
    fresh += "retrieval=green:200, search=green:15)"
    storage.update(CaseInsensitiveDict({"X-Throttling-Control": fresh}))

    assert_block_remaining(storage, "search", 55 * 60)


def test_delay_ignores_ended_block_kept_by_another_service(storage):
    # Search was blocked for 1 minute and images for 1 hour, 5 minutes ago.
    control = "busy (images=black:0, inpadoc=green:60, other=green:1000, "
    control += "retrieval=green:200, search=black:0)"
    storage.update(
        CaseInsensitiveDict(
            {"X-Throttling-Control": control, "Retry-After": 60 * 60 * 1000}
        )
    )
    with storage.db:
        storage.db.execute(
            "UPDATE throttle_history SET search_retry_after=?", (60 * 1000,)
        )
    age_snapshots(storage, 5)
    fresh = "busy (images=black:0, inpadoc=green:60, other=green:1000, "
    fresh += "retrieval=green:200, search=red:5)"
    storage.update(CaseInsensitiveDict({"X-Throttling-Control": fresh}))

    assert storage.delay_for("search") == 60.0 / 5


def test_delay_ignores_ended_block_within_window(storage):
    # Search was blocked for 10 seconds, 20 seconds ago; OPS now says red:2.
    storage.update(black_search_header(10 * 1000))
    age_snapshots(storage, 20 / 60)
    control = "busy (images=green:200, inpadoc=green:60, other=green:1000, "
    control += "retrieval=green:200, search=red:2)"
    storage.update(CaseInsensitiveDict({"X-Throttling-Control": control}))

    assert storage.delay_for("search") == 60.0 / 2

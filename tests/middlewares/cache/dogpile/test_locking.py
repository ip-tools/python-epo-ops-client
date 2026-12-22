import portalocker
import pytest

from epo_ops.middlewares.cache.dogpile import locking
from epo_ops.middlewares.cache.dogpile.locking import PortalockerFileLock


def test_portalocker_file_lock_blocks_concurrent_writer(tmp_path):
    filename = str(tmp_path / "cache.dbm.lock")
    first = PortalockerFileLock(filename)
    second = PortalockerFileLock(filename)
    assert first.acquire_write_lock(wait=True)
    try:
        assert not second.acquire_write_lock(wait=False)
    finally:
        first.release_write_lock()


def test_portalocker_file_lock_tracks_open_state(tmp_path):
    lock = PortalockerFileLock(str(tmp_path / "cache.dbm.lock"))
    assert not lock.is_open
    assert lock.acquire_write_lock(wait=True)
    assert lock.is_open
    lock.release_write_lock()
    assert not lock.is_open


def test_portalocker_file_lock_release_without_acquire(tmp_path):
    lock = PortalockerFileLock(str(tmp_path / "cache.dbm.lock"))
    lock.release_write_lock()
    assert not lock.is_open


def test_portalocker_file_lock_reraises_blocking_lock_failure(
    tmp_path, monkeypatch
):
    lock = PortalockerFileLock(str(tmp_path / "cache.dbm.lock"))
    handles = []

    def fail_lock(file_handle, flags):
        handles.append(file_handle)
        raise portalocker.LockException("locked")

    monkeypatch.setattr(locking.portalocker, "lock", fail_lock)
    with pytest.raises(portalocker.LockException):
        lock.acquire_write_lock(wait=True)
    assert handles[0].closed
    assert not lock.is_open


def test_portalocker_file_lock_closes_handle_on_lock_error(
    tmp_path, monkeypatch
):
    lock = PortalockerFileLock(str(tmp_path / "cache.dbm.lock"))
    handles = []

    def fail_lock(file_handle, flags):
        handles.append(file_handle)
        raise RuntimeError("boom")

    monkeypatch.setattr(locking.portalocker, "lock", fail_lock)
    with pytest.raises(RuntimeError, match="boom"):
        lock.acquire_read_lock(wait=True)
    assert handles[0].closed
    assert not lock.is_open

# -*- coding: utf-8 -*-

import threading

import portalocker
from dogpile.cache.backends.file import AbstractFileLock


class PortalockerFileLock(AbstractFileLock):
    """Cross-platform file lock for dogpile.cache DBM backends."""

    def __init__(self, filename):
        self._filedescriptor = threading.local()
        self.filename = filename

    @property
    def is_open(self):
        return hasattr(self._filedescriptor, "file")

    def acquire_read_lock(self, wait):
        return self._acquire(wait, portalocker.LOCK_SH)

    def acquire_write_lock(self, wait):
        return self._acquire(wait, portalocker.LOCK_EX)

    def release_read_lock(self):
        self._release()

    def release_write_lock(self):
        self._release()

    def _acquire(self, wait, lockflag):
        flags = lockflag
        if not wait:
            flags |= portalocker.LOCK_NB
        file_handle = open(self.filename, "a+")
        try:
            portalocker.lock(file_handle, flags)
        except portalocker.LockException:
            file_handle.close()
            if not wait:
                return False
            raise
        except Exception:
            file_handle.close()
            raise
        self._filedescriptor.file = file_handle
        return True

    def _release(self):
        file_handle = getattr(self._filedescriptor, "file", None)
        if file_handle is None:
            return
        try:
            portalocker.unlock(file_handle)
        finally:
            file_handle.close()
            del self._filedescriptor.file

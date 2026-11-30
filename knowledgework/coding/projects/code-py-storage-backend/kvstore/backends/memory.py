"""A backend that keeps everything in a dict: gone when the process ends."""
from kvstore.backends.base import Backend


class MemoryBackend(Backend):
    def __init__(self):
        self._data = {}

    def get(self, key):
        return self._data[key]

    def set(self, key, value):
        self._data[key] = value

    def delete(self, key):
        del self._data[key]

    def keys(self):
        return sorted(self._data)

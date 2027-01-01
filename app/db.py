"""Small, in-memory document store. Only the example is shared."""

from collections import OrderedDict
from secrets import token_urlsafe
from threading import Lock
from time import monotonic


class Store:
    def __init__(self, example, limit=20, ttl=1800):
        self.example = example
        self.limit = limit
        self.ttl = ttl
        self.lock = Lock()
        self.entries = OrderedDict()

    def expire(self):
        with self.lock:
            while self.entries and next(iter(self.entries.values()))[0] <= monotonic():
                self.entries.popitem(last=False)

    def put(self, index):
        key = token_urlsafe(32)
        with self.lock:
            self.entries[key] = (monotonic() + self.ttl, index)
            while len(self.entries) > self.limit:
                self.entries.popitem(last=False)
        return key

    def get(self, key):
        if key == "sample":
            return self.example
        with self.lock:
            expiry, index = self.entries.pop(key, (0, None))
            if expiry <= monotonic():
                return None
            self.entries[key] = (monotonic() + self.ttl, index)
            return index

    def remove(self, key):
        with self.lock:
            self.entries.pop(key, None)

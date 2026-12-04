"""Size-capped LRU cache bookkeeping.

This module tracks cache entries and their byte sizes without touching the
real browser cache directories. It enforces a per-cache byte budget and evicts
least-recently-used entries when the budget is exceeded. The actual on-disk
cache directories are owned by the browser kernel; this layer decides what may
be retained and reports eviction decisions.

Entry keys are opaque strings (e.g. a resource URL or cache subdirectory name).
"""

from __future__ import annotations

from collections import OrderedDict
from dataclasses import dataclass, field
from typing import Dict, List, Optional


@dataclass
class CacheEntry:
    key: str
    size_bytes: int


class SizeCappedLRU:
    """LRU cache with a hard byte-size budget.

    Accessing an entry marks it most-recently-used. Inserting an entry beyond
    the budget evicts the oldest entries until the total size fits.
    """

    def __init__(self, max_bytes: int, name: str = "cache") -> None:
        if max_bytes < 0:
            raise ValueError("max_bytes must be >= 0")
        self.max_bytes = max_bytes
        self.name = name
        self._entries: OrderedDict[str, int] = OrderedDict()
        self._total_bytes = 0

    @property
    def total_bytes(self) -> int:
        return self._total_bytes

    @property
    def entry_count(self) -> int:
        return len(self._entries)

    def get(self, key: str) -> Optional[int]:
        """Return entry size and mark it MRU; None if absent."""
        if key not in self._entries:
            return None
        self._entries.move_to_end(key)
        return self._entries[key]

    def put(self, key: str, size_bytes: int) -> List[str]:
        """Insert or update an entry; return keys evicted during this call."""
        if size_bytes < 0:
            raise ValueError("size_bytes must be >= 0")

        if key in self._entries:
            old_size = self._entries[key]
            self._total_bytes -= old_size
            self._entries.pop(key)
        else:
            old_size = 0

        self._entries[key] = size_bytes
        self._total_bytes += size_bytes
        self._entries.move_to_end(key)

        evicted: List[str] = []
        while self._total_bytes > self.max_bytes and self._entries:
            oldest_key, oldest_size = self._entries.popitem(last=False)
            self._total_bytes -= oldest_size
            evicted.append(oldest_key)
        return evicted

    def remove(self, key: str) -> bool:
        """Remove an entry; True if it existed."""
        if key not in self._entries:
            return False
        size = self._entries.pop(key)
        self._total_bytes -= size
        return True

    def clear(self) -> List[str]:
        """Drop all entries; return removed keys."""
        keys = list(self._entries.keys())
        self._entries.clear()
        self._total_bytes = 0
        return keys

    def snapshot(self) -> Dict[str, object]:
        return {
            "name": self.name,
            "max_bytes": self.max_bytes,
            "total_bytes": self._total_bytes,
            "entry_count": len(self._entries),
            "keys": list(self._entries.keys()),
        }

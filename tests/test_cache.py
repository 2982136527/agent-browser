"""Tests for the size-capped LRU cache bookkeeping."""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agentbrowser.storage.cache import SizeCappedLRU


class TestSizeCappedLRU(unittest.TestCase):
    def test_insert_and_lookup(self) -> None:
        cache = SizeCappedLRU(max_bytes=100)
        self.assertIsNone(cache.get("a"))
        cache.put("a", 30)
        self.assertEqual(cache.get("a"), 30)

    def test_budget_evicts_lru(self) -> None:
        cache = SizeCappedLRU(max_bytes=60)
        cache.put("a", 20)
        cache.put("b", 20)
        cache.put("c", 20)
        # Access a so it becomes MRU; b should be evicted next.
        cache.get("a")
        evicted = cache.put("d", 20)
        self.assertIn("b", evicted)
        self.assertNotIn("b", cache._entries)
        self.assertIn("a", cache._entries)
        self.assertIn("d", cache._entries)

    def test_total_bytes_tracks_entries(self) -> None:
        cache = SizeCappedLRU(max_bytes=100)
        cache.put("a", 40)
        cache.put("b", 25)
        self.assertEqual(cache.total_bytes, 65)
        cache.remove("a")
        self.assertEqual(cache.total_bytes, 25)

    def test_clear_drops_all(self) -> None:
        cache = SizeCappedLRU(max_bytes=100)
        cache.put("a", 10)
        cache.put("b", 10)
        removed = cache.clear()
        self.assertEqual(set(removed), {"a", "b"})
        self.assertEqual(cache.total_bytes, 0)
        self.assertEqual(cache.entry_count, 0)


if __name__ == "__main__":
    unittest.main()

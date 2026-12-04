"""Tests for session Profile lifecycle management."""

import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agentbrowser.core.config import AppConfig
from agentbrowser.storage.session import SessionManager


class TestSessionManager(unittest.TestCase):
    def _make_config(self, root: Path) -> AppConfig:
        config = AppConfig()
        config.profile_root = root
        return config

    def test_create_and_destroy_session(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "profiles"
            manager = SessionManager(self._make_config(root))
            session = manager.create_session()
            self.assertTrue(session.profile_dir.exists())
            self.assertEqual(len(manager.list_sessions()), 1)

            manager.destroy_session(session.session_id)
            self.assertFalse(session.profile_dir.exists())
            self.assertEqual(len(manager.list_sessions()), 0)

    def test_clear_site_storage_removes_cache_dirs(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "profiles"
            manager = SessionManager(self._make_config(root))
            session = manager.create_session()
            cache_dir = session.profile_dir / "Cache"
            cache_dir.mkdir()
            (cache_dir / "resource.bin").write_bytes(b"x" * 128)

            cleaned = manager.clear_site_storage(session.session_id)
            self.assertIn("Cache", cleaned)
            self.assertFalse(cache_dir.exists())

    def test_disk_bytes_counts_profile_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "profiles"
            manager = SessionManager(self._make_config(root))
            session = manager.create_session()
            (session.profile_dir / "data.bin").write_bytes(b"y" * 64)
            size = manager.profile_disk_bytes(session.session_id)
            self.assertEqual(size, 64)

    def test_unknown_session_raises(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            manager = SessionManager(self._make_config(Path(tmp)))
            with self.assertRaises(KeyError):
                manager.destroy_session("does-not-exist")


if __name__ == "__main__":
    unittest.main()

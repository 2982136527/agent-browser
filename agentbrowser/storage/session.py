"""Temporary browser Profile lifecycle management.

Each Agent task owns a Session backed by an isolated Profile directory under
the configured profile root. On session end the directory (and its cache /
site-storage remnants) is removed when destroy-on-end is enabled.

Real Chromium Profile subdirectories (Cache, Code Cache, GPUCache, Media Cache,
Service Worker) are cleaned on destroy; the kernel-specific layout integration
is wired up when the browser binary layer lands.
"""

from __future__ import annotations

import shutil
import time
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional

from ..core.config import AppConfig

# Subdirectories treated as browser-managed cache / site storage on cleanup.
CACHE_SUBDIRS = (
    "Cache",
    "Code Cache",
    "GPUCache",
    "Media Cache",
    "Service Worker",
)


@dataclass
class Session:
    session_id: str
    profile_dir: Path
    created_at: float
    destroyed: bool = False
    url: Optional[str] = None


class SessionManager:
    """Create, track, and destroy isolated browser sessions."""

    def __init__(self, config: AppConfig) -> None:
        self._config = config
        self._sessions: Dict[str, Session] = {}

    def create_session(self) -> Session:
        """Create a new isolated session with its own Profile directory."""
        session_id = uuid.uuid4().hex
        profile_dir = self._config.profile_root / session_id
        profile_dir.mkdir(parents=True, exist_ok=True)
        session = Session(
            session_id=session_id,
            profile_dir=profile_dir,
            created_at=time.time(),
        )
        self._sessions[session_id] = session
        return session

    def get(self, session_id: str) -> Optional[Session]:
        return self._sessions.get(session_id)

    def list_sessions(self) -> List[Session]:
        return list(self._sessions.values())

    def set_url(self, session_id: str, url: str) -> None:
        session = self._require(session_id)
        session.url = url

    def clear_site_storage(self, session_id: str) -> List[str]:
        """Remove cache / site-storage subdirectories for one session.

        Returns the cleaned subdirectory names.
        """
        session = self._require(session_id)
        cleaned: List[str] = []
        for sub in CACHE_SUBDIRS:
            target = session.profile_dir / sub
            if target.exists():
                shutil.rmtree(target)
                cleaned.append(sub)
        return cleaned

    def destroy_session(self, session_id: str) -> None:
        """Destroy a session: clean managed subdirs and remove Profile dir."""
        session = self._require(session_id)
        if session.destroyed:
            return
        if self._config.storage.destroy_profile_on_session_end:
            self.clear_site_storage(session_id)
            if session.profile_dir.exists():
                shutil.rmtree(session.profile_dir)
        session.destroyed = True
        self._sessions.pop(session_id, None)

    def profile_disk_bytes(self, session_id: str) -> int:
        """Best-effort recursive byte size of the session Profile directory."""
        session = self._require(session_id)
        total = 0
        if not session.profile_dir.exists():
            return 0
        for path in session.profile_dir.rglob("*"):
            if path.is_file():
                total += path.stat().st_size
        return total

    def _require(self, session_id: str) -> Session:
        session = self._sessions.get(session_id)
        if session is None:
            raise KeyError(f"unknown session: {session_id}")
        return session

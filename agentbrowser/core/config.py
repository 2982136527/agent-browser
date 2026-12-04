"""Configuration loading for agent-browser.

Defaults mirror ``config/default.toml``. A TOML file can override values;
only the sections and keys the product layer reads are parsed here to keep
the dependency surface small (no third-party TOML library required at runtime).
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Optional


@dataclass
class CacheConfig:
    http_cache_max_bytes: int = 262_144_000
    code_cache_max_bytes: int = 131_072_000
    gpu_cache_max_bytes: int = 131_072_000
    media_cache_max_bytes: int = 131_072_000
    eviction: str = "lru"


@dataclass
class StorageConfig:
    per_session_isolation: bool = True
    destroy_profile_on_session_end: bool = True
    persist_history: bool = False
    persist_media_cache: bool = False


@dataclass
class SessionConfig:
    idle_timeout_sec: int = 600
    max_active_sessions: int = 8


@dataclass
class HeadlessConfig:
    enabled: bool = True


@dataclass
class AppConfig:
    cache: CacheConfig = field(default_factory=CacheConfig)
    storage: StorageConfig = field(default_factory=StorageConfig)
    session: SessionConfig = field(default_factory=SessionConfig)
    headless: HeadlessConfig = field(default_factory=HeadlessConfig)
    # Root directory for temporary session profiles.
    profile_root: Path = field(default_factory=lambda: Path(".profiles"))


def _parse_toml_simple(text: str) -> Dict[str, Dict[str, object]]:
    """Minimal TOML subset parser: [section] and key = value lines.

    Supports int, bool, and quoted string values. Enough for default.toml;
    extend here if the config schema grows.
    """
    result: Dict[str, Dict[str, object]] = {}
    section: Optional[str] = None
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("[") and line.endswith("]"):
            section = line[1:-1].strip()
            result.setdefault(section, {})
            continue
        if section is None or "=" not in line:
            continue
        key, value = (part.strip() for part in line.split("=", 1))
        result[section][key] = _coerce(value)
    return result


def _coerce(value: str) -> object:
    value = value.strip()
    if value.startswith('"') and value.endswith('"'):
        return value[1:-1]
    if value.lower() in ("true", "false"):
        return value.lower() == "true"
    try:
        return int(value)
    except ValueError:
        return value


def load_config(path: Optional[os.PathLike[str]] = None) -> AppConfig:
    """Load configuration from a TOML file, falling back to defaults."""
    config = AppConfig()
    if path is None:
        return config

    text = Path(path).read_text(encoding="utf-8")
    data = _parse_toml_simple(text)

    if "cache" in data:
        c = data["cache"]
        config.cache.http_cache_max_bytes = int(c.get("http_cache_max_bytes", config.cache.http_cache_max_bytes))
        config.cache.code_cache_max_bytes = int(c.get("code_cache_max_bytes", config.cache.code_cache_max_bytes))
        config.cache.gpu_cache_max_bytes = int(c.get("gpu_cache_max_bytes", config.cache.gpu_cache_max_bytes))
        config.cache.media_cache_max_bytes = int(c.get("media_cache_max_bytes", config.cache.media_cache_max_bytes))
        config.cache.eviction = str(c.get("eviction", config.cache.eviction))
    if "storage" in data:
        s = data["storage"]
        config.storage.per_session_isolation = bool(s.get("per_session_isolation", config.storage.per_session_isolation))
        config.storage.destroy_profile_on_session_end = bool(
            s.get("destroy_profile_on_session_end", config.storage.destroy_profile_on_session_end)
        )
        config.storage.persist_history = bool(s.get("persist_history", config.storage.persist_history))
        config.storage.persist_media_cache = bool(s.get("persist_media_cache", config.storage.persist_media_cache))
    if "session" in data:
        sess = data["session"]
        config.session.idle_timeout_sec = int(sess.get("idle_timeout_sec", config.session.idle_timeout_sec))
        config.session.max_active_sessions = int(sess.get("max_active_sessions", config.session.max_active_sessions))
    if "headless" in data:
        h = data["headless"]
        config.headless.enabled = bool(h.get("enabled", config.headless.enabled))
    return config

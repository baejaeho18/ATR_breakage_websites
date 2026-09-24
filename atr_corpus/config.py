"""Runtime configuration. Endpoints and credentials come only from the environment."""

from __future__ import annotations

import os
import socket
from dataclasses import dataclass, field
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_SOURCES = REPO_ROOT / "config" / "sources.yaml"
PARSER_SCRIPT = REPO_ROOT / "parser" / "parse_rules.mjs"


class ConfigError(RuntimeError):
    pass


def env(name: str, default: str | None = None, *, required: bool = False) -> str | None:
    value = os.environ.get(name, default)
    if required and not value:
        raise ConfigError(f"environment variable {name} is required")
    return value


def assert_compute_host() -> None:
    """Refuse to run on the gitlab node; optionally require a websec host.

    ATR_FORBIDDEN_HOST_SUBSTR (default "gitlab") blocks matching hostnames.
    ATR_REQUIRED_HOST_PREFIX (e.g. "websec"), when set, must prefix the hostname.
    """
    host = socket.gethostname().lower()
    forbidden = (env("ATR_FORBIDDEN_HOST_SUBSTR", "gitlab") or "").lower()
    if forbidden and forbidden in host:
        raise ConfigError(f"refusing to compute on host {host!r} (matches {forbidden!r})")
    required = (env("ATR_REQUIRED_HOST_PREFIX") or "").lower()
    if required and not host.startswith(required):
        raise ConfigError(f"host {host!r} does not start with ATR_REQUIRED_HOST_PREFIX={required!r}")


@dataclass
class Source:
    list_source: str
    repo_full_name: str
    list_globs: list[str]
    history_paths: list[str]
    hash_ref_repo: str
    resolve_commit_prs: bool = False

    @property
    def owner(self) -> str:
        return self.repo_full_name.split("/")[0]

    @property
    def repo(self) -> str:
        return self.repo_full_name.split("/")[1]


@dataclass
class Settings:
    sources: list[Source]
    priority_weights: dict[str, float]
    recency_half_life_years: float
    data_dir: Path = field(default_factory=lambda: Path(env("ATR_DATA_DIR", "/data/atr") or "/data/atr"))

    def source(self, name: str) -> Source:
        for s in self.sources:
            if s.list_source == name:
                return s
        raise ConfigError(f"unknown list_source {name!r}")

    def repo_dir(self, src: Source) -> Path:
        return self.data_dir / "repos" / src.list_source


def load_settings(path: Path | None = None) -> Settings:
    path = path or Path(env("ATR_SOURCES_CONFIG", str(DEFAULT_SOURCES)))
    raw = yaml.safe_load(path.read_text())
    return Settings(
        sources=[Source(**s) for s in raw["sources"]],
        priority_weights=raw["priority_weights"],
        recency_half_life_years=float(raw["recency_half_life_years"]),
    )

"""Resolve plugin data and CLI logs without caching environment defaults."""

import os
import sys
from pathlib import Path


def _root(env, name):
    value = env.get(name, "").strip()
    return Path(value) if value else None


def _override(env, name, home):
    value = env.get(name, "").strip()
    if value == "~":
        return str(home)
    if value.startswith(("~/", "~\\")):
        return str(home / value[2:])
    return os.path.expanduser(value) if value else None


def _existing(path):
    try:
        return path.is_dir()
    except OSError:
        return False


def _has_logs(path):
    try:
        return any(entry.is_file() for entry in path.glob("cli-*.log"))
    except OSError:
        return False


def _under(env, names, suffix):
    return [root / suffix for name in names if (root := _root(env, name)) is not None]


def resolve_state_dir(platform=None, env=None, home=None):
    platform = sys.platform if platform is None else platform
    env = os.environ if env is None else env
    home = Path(os.path.expanduser("~") if home is None else home)
    fallback = home / ".gemini/config/plugins/agy-anti-drift/data"
    for name in ("AGY_ANTI_DRIFT_STATE_DIR", "PLUGIN_DATA"):
        override = _override(env, name, home)
        if override:
            return override

    candidates = [fallback]
    if platform == "darwin":
        candidates.append(home / "Library/Application Support/antigravity-cli/plugins/agy-anti-drift/data")
    elif platform == "win32":
        candidates.extend(_under(env, ("LOCALAPPDATA", "APPDATA"),
                                 "antigravity-cli/plugins/agy-anti-drift/data"))
    else:
        candidates.extend(_under(env, ("XDG_STATE_HOME", "XDG_CONFIG_HOME"), "agy-anti-drift"))
    return str(next((path for path in candidates if _existing(path)), fallback))


def resolve_log_dir(platform=None, env=None, home=None):
    platform = sys.platform if platform is None else platform
    env = os.environ if env is None else env
    home = Path(os.path.expanduser("~") if home is None else home)
    fallback = home / ".gemini/antigravity-cli/log"
    override = _override(env, "AGY_ANTI_DRIFT_LOG_DIR", home)
    if override:
        return override

    candidates = [fallback]
    if platform == "darwin":
        candidates.extend([home / "Library/Logs/antigravity-cli",
                           home / "Library/Application Support/antigravity-cli/log"])
    elif platform == "win32":
        candidates.extend(_under(env, ("LOCALAPPDATA", "APPDATA"), "antigravity-cli/log"))
        candidates.extend(_under(env, ("USERPROFILE",), ".gemini/antigravity-cli/log"))
    else:
        candidates.extend(_under(env, ("XDG_STATE_HOME", "XDG_CACHE_HOME"), "antigravity-cli/log"))
    existing = [path for path in candidates if _existing(path)]
    return str(next((path for path in existing if _has_logs(path)),
                    existing[0] if existing else fallback))

"""Fail closed unless executed in a dedicated loopback-only network namespace."""
import os
from pathlib import Path
import socket
import sys

def require_isolation(repo):
    if sys.platform != "linux" or {name for _, name in socket.if_nameindex()} != {"lo"}:
        raise RuntimeError("QA02A requires an isolated Linux network namespace (loopback only)")
    if (Path(repo) / ".streamlit/secrets.toml").exists():
        raise RuntimeError("Refusing checkout containing Streamlit secrets")

def app_environment(home, repo, output):
    # Deliberate allowlist: no inherited tokens, cloud configuration, proxy
    # settings, credentials or authenticated HOME.
    env = {key: os.environ[key] for key in ("PATH", "LANG", "LC_ALL", "TZ", "LD_LIBRARY_PATH")
           if key in os.environ}
    env.update(HOME=str(home), XDG_CONFIG_HOME=str(home / ".config"),
               XDG_CACHE_HOME=str(home / ".cache"), QA02_REPO=str(repo),
               QA02_OUTPUT=str(output), PYTHONHASHSEED="0",
               STREAMLIT_BROWSER_GATHER_USAGE_STATS="false")
    return env

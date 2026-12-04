"""Shared helpers: find the ads workspace, read its config and the project's .env.

Workspace = the folder with config.json, matrix.csv, ui/, music/, modules/, ads/ (created by the setup skill,
by default ./ads in your project). Override with the environment variable ADS_WORKSPACE.
The .env file is looked up in the workspace's parent folder (your project root), then in the workspace.
"""
import json, os, pathlib, sys

for _s in (sys.stdout, sys.stderr):   # UTF-8 output on Windows consoles (names with accents, ×, –)
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except AttributeError: pass

PLUGIN = pathlib.Path(__file__).resolve().parent.parent
ENGINE = PLUGIN / "engine"


def find_ws(start=None):
    env = os.environ.get("ADS_WORKSPACE")
    if env:
        p = pathlib.Path(env).expanduser().resolve()
        if (p / "config.json").exists(): return p
        sys.exit(f"ADS_WORKSPACE={env} has no config.json")
    here = pathlib.Path(start or os.getcwd()).resolve()
    if here.is_file(): here = here.parent
    for d in [here, *here.parents]:
        if (d / "config.json").exists() and (d / "matrix.csv").exists(): return d
        if (d / "ads" / "config.json").exists(): return d / "ads"
    sys.exit("No ads workspace found (config.json + matrix.csv). Run the setup skill first, "
             "or set ADS_WORKSPACE to the workspace folder.")


def config(ws):
    return json.loads((ws / "config.json").read_text(encoding="utf-8"))


def env(name, ws=None, default=None):
    """Value from the real environment, else from .env (project root, then workspace)."""
    v = os.environ.get(name)
    if v: return v
    ws = ws or find_ws()
    for f in (ws.parent / ".env", ws / ".env"):
        if not f.exists(): continue
        for line in f.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line.startswith("#") or "=" not in line: continue
            k, val = line.split("=", 1)
            if k.strip() == name:
                val = val.split(" #", 1)[0].strip().strip('"').strip("'")
                if val: return val
    return default

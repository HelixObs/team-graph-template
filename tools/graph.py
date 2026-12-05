#!/usr/bin/env python3
"""Build, check and view this team's system graph.

    python3 tools/graph.py build            # systems/nodes/ → graph.json
    python3 tools/graph.py check [--draft]  # build, then check it together with the site's shared nodes
    python3 tools/graph.py view [--port N]  # build and check, then open it in a viewer on this machine

Needs Python 3.9+ and PyYAML (pip install pyyaml). Settings are in
graph.config.json. To read a private site graph, set GITHUB_TOKEN or log in
with the GitHub CLI (gh auth login).
"""

from __future__ import annotations

import datetime as dt
import functools
import http.server
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NODES = ROOT / "systems" / "nodes"
OUT = ROOT / "graph.json"
CACHE = ROOT / ".cache"
ID_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
RELEASE_ASSET = re.compile(r"^https://github\.com/([^/]+/[^/]+)/releases/(?:download/([^/]+)|latest/download)/([^/]+)$")


def config() -> dict:
    with open(ROOT / "graph.config.json", encoding="utf-8") as f:
        return json.load(f)


def checker():
    spec = importlib.util.spec_from_file_location("check_graph", ROOT / "tools" / "check_graph.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# ── build ─────────────────────────────────────────────────────────────────────

def _plain(value):
    """YAML turns 2026-12-01 into a date; the graph wants the text."""
    if isinstance(value, dict):
        return {k: _plain(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_plain(v) for v in value]
    if isinstance(value, (dt.date, dt.datetime)):
        return value.isoformat()
    return value


def build() -> tuple[dict, list[str]]:
    """(the graph, layout errors) from systems/nodes/<kind>/<id>.yaml."""
    try:
        import yaml
    except ImportError:
        sys.exit("graph.py needs PyYAML: pip install pyyaml")
    kinds = checker().KINDS
    errors, nodes = [], []
    if not NODES.is_dir():
        return {"nodes": []}, ["systems/nodes/ is missing"]
    for entry in sorted(NODES.iterdir()):
        if entry.name.startswith("."):
            continue
        where = f"systems/nodes/{entry.name}"
        if not entry.is_dir():
            if entry.suffix in (".yaml", ".yml"):
                errors.append(f"{where}: move it into the folder for its kind, e.g. systems/nodes/service/")
            continue
        if entry.name not in kinds:
            errors.append(f"{where}/: not a kind; folders must be one of {', '.join(sorted(kinds))}")
            continue
        for file in sorted(entry.iterdir()):
            if file.suffix not in (".yaml", ".yml"):
                continue
            where = f"systems/nodes/{entry.name}/{file.name}"
            try:
                node = _plain(yaml.safe_load(file.read_text(encoding="utf-8")))
            except yaml.YAMLError as exc:
                errors.append(f"{where}: not valid YAML: {exc}")
                continue
            if not isinstance(node, dict):
                errors.append(f"{where}: must hold one node, as YAML fields")
                continue
            if node.get("kind") != entry.name:
                errors.append(f"{where}: kind {node.get('kind')!r} doesn't match its folder; move it to systems/nodes/{node.get('kind')}/")
            if node.get("id") != file.stem:
                errors.append(f"{where}: id {node.get('id')!r} must match the file name")
            node["path"] = where
            nodes.append(node)
    graph = {"generated": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "nodes": nodes}
    OUT.write_text(json.dumps(graph, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return graph, errors


# ── the site's shared nodes ───────────────────────────────────────────────────

def _token() -> str:
    if os.environ.get("GITHUB_TOKEN"):
        return os.environ["GITHUB_TOKEN"]
    if shutil.which("gh"):
        r = subprocess.run(["gh", "auth", "token"], capture_output=True, text=True)
        if r.returncode == 0:
            return r.stdout.strip()
    return ""


def _get(url: str, accept: str = "") -> bytes:
    headers = {"User-Agent": "team-graph"}
    if accept:
        headers["Accept"] = accept
    token = _token()
    if token and re.match(r"^https://(api\.)?github\.com/|^https://raw\.githubusercontent\.com/", url):
        headers["Authorization"] = f"Bearer {token}"
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=20) as r:
        return r.read()


def _fetch(url: str) -> bytes:
    m = RELEASE_ASSET.match(url)
    if not m:
        return _get(url)
    repo, tag, name = m.groups()
    release = json.loads(_get(f"https://api.github.com/repos/{repo}/releases/" + (f"tags/{tag}" if tag else "latest"),
                              "application/vnd.github+json"))
    asset = next((a for a in release.get("assets", []) if a["name"] == name), None)
    if asset is None:
        raise urllib.error.URLError(f"the release has no {name}")
    return _get(asset["url"], "application/octet-stream")


def site_graph() -> tuple[dict | None, str]:
    """(the site graph, or None and why); a copy is kept in .cache/ for when the network is down."""
    url = config().get("site_graph", "")
    cached = CACHE / "site-graph.json"
    try:
        data = json.loads(_fetch(url))
        if not isinstance(data, dict) or not isinstance(data.get("nodes"), list):
            raise ValueError("it has no nodes list")
        CACHE.mkdir(exist_ok=True)
        cached.write_text(json.dumps(data), encoding="utf-8")
        return data, ""
    except (OSError, ValueError) as exc:
        if cached.exists():
            return json.loads(cached.read_text(encoding="utf-8")), f"could not fetch the site graph ({exc}); using the copy from {_age(cached)}"
        return None, f"could not fetch the site graph from {url} ({exc}); references to shared nodes can't be checked"


def _age(path: Path) -> str:
    return dt.datetime.fromtimestamp(path.stat().st_mtime).strftime("%Y-%m-%d %H:%M")


# ── check ─────────────────────────────────────────────────────────────────────

def _ids_in(message: str) -> list[str]:
    if message.startswith("runs_on loop: "):
        return message[len("runs_on loop: "):].split(" → ")
    head = message.split(":", 1)[0]
    return [head] if ID_RE.match(head) else []


def check(draft: bool = False) -> tuple[dict, dict | None, list[str], list[str]]:
    """(this graph, the site graph, errors, warnings) for this team's nodes, checked with the site's."""
    graph, errors = build()
    warnings: list[str] = []
    site, problem = site_graph()
    if problem:
        warnings.append(problem)
    shared = [n for n in (site or {}).get("nodes", []) if isinstance(n, dict)]
    shared_ids = {n.get("id") for n in shared}
    mine = {n.get("id") for n in graph["nodes"]}
    for nid in sorted(mine & shared_ids):
        errors.append(f"{nid}: the site graph already has this id; point at the shared node instead of copying it")

    found_errors, found_warnings = checker().check({"nodes": shared + [n for n in graph["nodes"] if n.get("id") not in shared_ids]}, draft)
    for msg in found_errors:
        ids = _ids_in(msg)
        if ids and not set(ids) & mine:
            continue  # about the site's own nodes, not this team's
        if not ids and not msg.startswith("nodes["):
            continue
        if " is not a node" in msg:
            warnings.append(f"{msg} in this graph or the site graph; fine if another team's graph has it")
        else:
            errors.append(msg)
    warnings += [w for w in found_warnings if set(_ids_in(w)) & mine or w.startswith("data-flow cycle")]
    return graph, site, errors, warnings


def _report(graph: dict, errors: list[str], warnings: list[str]) -> None:
    for w in warnings:
        print(f"warning: {w}")
    for e in errors:
        print(f"error: {e}")
    edges = sum(len(n.get("depends_on") or []) + len(n.get("flows_to") or []) for n in graph["nodes"])
    print(f"{len(graph['nodes'])} nodes, {edges} edges: {len(errors)} error(s), {len(warnings)} warning(s)")


# ── view ──────────────────────────────────────────────────────────────────────

def view(port: int) -> None:
    graph, site, errors, warnings = check()
    _report(graph, errors, warnings)
    out = CACHE / "view"
    out.mkdir(parents=True, exist_ok=True)
    shutil.copy(ROOT / "viewer" / "index.html", out / "index.html")
    (out / "graph.json").write_text(json.dumps(graph), encoding="utf-8")
    (out / "site.json").write_text(json.dumps(site or {"nodes": []}), encoding="utf-8")
    (out / "check.json").write_text(json.dumps({"team": config().get("team", ""), "errors": errors, "warnings": warnings}),
                                    encoding="utf-8")
    handler = functools.partial(_QuietHandler, directory=str(out))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", port), handler)
    url = f"http://127.0.0.1:{server.server_address[1]}/"
    print(f"Viewer at {url} (Ctrl-C to stop). Run it again after changing a node file.")
    if not os.environ.get("NO_BROWSER"):
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


class _QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def main(argv: list[str]) -> int:
    if not argv or argv[0] not in ("build", "check", "view"):
        print(__doc__.strip(), file=sys.stderr)
        return 2
    if argv[0] == "build":
        graph, errors = build()
        for e in errors:
            print(f"error: {e}")
        print(f"wrote graph.json: {len(graph['nodes'])} nodes, {len(errors)} error(s)")
        return 1 if errors else 0
    if argv[0] == "check":
        graph, _, errors, warnings = check("--draft" in argv)
        _report(graph, errors, warnings)
        return 1 if errors else 0
    port = int(argv[argv.index("--port") + 1]) if "--port" in argv else 8000
    view(port)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

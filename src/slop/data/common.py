"""Shared helpers for the data collectors: polite HTTP, paths, manifests.

Standard library only. Every request:
- uses a generic User-Agent (no personal names or emails),
- respects robots.txt (and its Crawl-delay, if larger than our own delay),
- waits at least MIN_DELAY seconds between requests to the same host.
"""
from __future__ import annotations

import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser
from pathlib import Path

USER_AGENT = "anti-ai-slop-research/0.1"
MIN_DELAY = 2.0  # seconds between requests to one host

REPO = Path(__file__).resolve().parents[3]
RAW = REPO / "data" / "raw"
PROCESSED = REPO / "data" / "processed"


class Fetcher:
    def __init__(self, min_delay: float = MIN_DELAY, check_robots: bool = True,
                 extra_headers: dict | None = None):
        self.min_delay = min_delay
        self.check_robots = check_robots
        self.extra_headers = extra_headers or {}
        self._last: dict[str, float] = {}
        self._robots: dict[str, urllib.robotparser.RobotFileParser | None] = {}
        self._crawl_delay: dict[str, float] = {}
        self.requests = 0

    def _robot(self, url: str):
        p = urllib.parse.urlsplit(url)
        key = f"{p.scheme}://{p.netloc}"
        if key not in self._robots:
            rp = urllib.robotparser.RobotFileParser()
            try:
                self._wait(p.netloc)
                req = urllib.request.Request(key + "/robots.txt",
                                             headers={"User-Agent": USER_AGENT})
                with urllib.request.urlopen(req, timeout=30) as r:
                    lines = r.read().decode("utf-8", "replace").splitlines()
                rp.parse(lines)
                # robotparser drops a Crawl-delay separated from its group by a blank
                # line; be conservative and honour the largest Crawl-delay in the file.
                delays = [float(m.group(1)) for ln in lines
                          if (m := re.match(r"\s*crawl-delay\s*:\s*([\d.]+)", ln, re.I))]
                if delays:
                    self._crawl_delay[p.netloc] = max(delays)
            except urllib.error.HTTPError as e:
                # 4xx: no robots.txt means everything is allowed
                rp.parse([] if 400 <= e.code < 500 else ["User-agent: *", "Disallow: /"])
            except Exception:
                rp.parse([])
            self._robots[key] = rp
        return self._robots[key]

    def _delay_for(self, netloc: str) -> float:
        return max(self.min_delay, self._crawl_delay.get(netloc, 0.0))

    def _wait(self, netloc: str):
        last = self._last.get(netloc)
        if last is not None:
            gap = time.monotonic() - last
            need = self._delay_for(netloc)
            if gap < need:
                time.sleep(need - gap)
        self._last[netloc] = time.monotonic()

    def get(self, url: str, retries: int = 3, headers: dict | None = None) -> bytes:
        netloc = urllib.parse.urlsplit(url).netloc
        if self.check_robots and not self._robot(url).can_fetch(USER_AGENT, url):
            raise PermissionError(f"robots.txt disallows {url}")
        h = {"User-Agent": USER_AGENT, **self.extra_headers, **(headers or {})}
        err = None
        for attempt in range(retries):
            self._wait(netloc)
            self.requests += 1
            try:
                with urllib.request.urlopen(urllib.request.Request(url, headers=h),
                                            timeout=60) as r:
                    return r.read()
            except urllib.error.HTTPError as e:
                err = e
                if e.code in (429, 500, 502, 503, 504):
                    wait = int(e.headers.get("Retry-After", "0") or 0) or 30 * (attempt + 1)
                    if wait > 300:
                        print(f"  rate limited; waiting {wait}s as the server asks", flush=True)
                    time.sleep(min(wait, 3700))
                    continue
                raise
            except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
                err = e
                time.sleep(10 * (attempt + 1))
        raise RuntimeError(f"failed after {retries} tries: {url}: {err}")

    def get_text(self, url: str, **kw) -> str:
        return self.get(url, **kw).decode("utf-8", "replace")

    def get_json(self, url: str, **kw):
        return json.loads(self.get(url, **kw).decode("utf-8"))


def load_manifest(voice: str) -> dict:
    path = RAW / voice / "manifest.json"
    if path.exists():
        return json.loads(path.read_text())
    return {"voice": voice, "items": {}}


def save_manifest(voice: str, manifest: dict):
    path = RAW / voice / "manifest.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(manifest, indent=1, ensure_ascii=False))
    os.replace(tmp, path)


def write_atomic(path: Path, data: str | bytes):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".part")
    if isinstance(data, str):
        tmp.write_text(data, encoding="utf-8")
    else:
        tmp.write_bytes(data)
    os.replace(tmp, path)


def dir_size_mb(path: Path) -> float:
    return sum(f.stat().st_size for f in path.rglob("*") if f.is_file()) / 1e6


MAX_MB = 500.0


def check_budget(voice: str):
    mb = dir_size_mb(RAW / voice) if (RAW / voice).exists() else 0.0
    if mb > MAX_MB:
        raise SystemExit(f"STOP: data/raw/{voice} is {mb:.0f} MB, over the {MAX_MB:.0f} MB limit")

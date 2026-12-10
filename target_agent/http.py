"""Bounded, retried HTTP with raw response artifacts and optional shared cache."""

import hashlib
import json
from pathlib import Path
import time
import urllib.error
import urllib.request


class HTTPClient:
    def __init__(self, cache_dir, timeout=30, refresh=False):
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.timeout = timeout
        self.refresh = refresh

    def get(self, url):
        path = self.cache_dir / (hashlib.sha256(url.encode()).hexdigest() + ".json")
        if path.exists() and not self.refresh:
            envelope = json.loads(path.read_text())
            return envelope
        for attempt in range(3):
            try:
                req = urllib.request.Request(url, headers={"Accept": "application/json", "User-Agent": "TargetDiscoveryAgent/0.1"})
                with urllib.request.urlopen(req, timeout=self.timeout) as response:
                    raw = response.read(25_000_001)
                if len(raw) > 25_000_000:
                    raise ValueError("response exceeds 25 MB; narrow the query")
                envelope = {"url": url, "retrieved_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "data": json.loads(raw)}
                tmp = path.with_suffix(".tmp")
                tmp.write_text(json.dumps(envelope, ensure_ascii=False))
                tmp.replace(path)
                return envelope
            except urllib.error.HTTPError as exc:
                if exc.code not in (429, 500, 502, 503, 504) or attempt == 2:
                    raise
            except (urllib.error.URLError, TimeoutError):
                if attempt == 2:
                    raise
            time.sleep(2 ** attempt)
        raise RuntimeError("HTTP retry limit reached")

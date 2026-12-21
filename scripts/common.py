"""Shared helpers for capture scripts: HTTP through the environment proxy, prompt loading, record writing."""
import csv
import json
import os
import ssl
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent.parent


def _ssl_context() -> ssl.SSLContext:
    bundle = os.environ.get("SSL_CERT_FILE") or os.path.expanduser("~/.ccr/ca-bundle.crt")
    return ssl.create_default_context(cafile=bundle) if os.path.exists(bundle) else ssl.create_default_context()


_OPENER = urllib.request.build_opener(urllib.request.HTTPSHandler(context=_ssl_context()))


def post_json(url: str, body: dict, headers: dict, timeout: int = 300, attempts: int = 3) -> dict:
    """POST JSON, retrying dropped connections and 429/5xx answers with backoff."""
    for attempt in range(1, attempts + 1):
        req = urllib.request.Request(url, data=json.dumps(body).encode(), method="POST",
                                     headers={"Content-Type": "application/json", **headers})
        try:
            with _OPENER.open(req, timeout=timeout) as resp:
                return json.loads(resp.read())
        except urllib.error.HTTPError as e:
            if e.code not in (429, 500, 502, 503, 504) or attempt == attempts:
                raise
        except (ConnectionError, TimeoutError, urllib.error.URLError):
            if attempt == attempts:
                raise
        time.sleep(5 * 2 ** (attempt - 1))


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


_NO_FOLLOW = urllib.request.build_opener(urllib.request.HTTPSHandler(context=_ssl_context()), _NoRedirect())


def resolve_redirect(url: str, timeout: int = 20) -> str:
    """Return where a redirect link (e.g. Gemini's vertexaisearch grounding links) points, without visiting the target."""
    req = urllib.request.Request(url, method="GET", headers={"User-Agent": "Mozilla/5.0"})
    try:
        with _NO_FOLLOW.open(req, timeout=timeout) as resp:
            return resp.headers.get("Location") or url
    except urllib.error.HTTPError as e:
        return e.headers.get("Location") or url
    except Exception:
        return url


def domain(url: str) -> str:
    host = urlsplit(url).netloc.lower()
    return host[4:] if host.startswith("www.") else host


def load_prompts(industry: str, only: list[str] | None = None) -> list[dict]:
    rows = list(csv.DictReader(open(ROOT / "prompts" / f"{industry}.csv")))
    return [r for r in rows if not only or r["prompt_id"] in only]


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def save_raw(run_id: str, name: str, payload: dict) -> str:
    path = ROOT / "runs" / run_id / "raw" / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False))
    return str(path.relative_to(ROOT))


def append_record(run_id: str, record: dict) -> None:
    path = ROOT / "runs" / run_id / "records.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a") as fh:
        fh.write(json.dumps(record, ensure_ascii=False) + "\n")


def api_key(var: str) -> str:
    """Real key from the env var, or a placeholder the environment proxy swaps for a saved network secret."""
    return os.environ.get(var) or "proxy-supplied-key"

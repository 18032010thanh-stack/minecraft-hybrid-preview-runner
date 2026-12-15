"""Measured events only. Credits and unmeasured comparisons stay null."""
from __future__ import annotations
from contextlib import contextmanager
from datetime import datetime, timezone
import json
from pathlib import Path
import time


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def peak_rss_bytes():
    try:
        import resource
        import sys
        n = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        return int(n if sys.platform == "darwin" else n * 1024)
    except (ImportError, AttributeError):
        return None


class Metrics:
    def __init__(self):
        self.events = []
        self.counts = {}

    def count(self, key, amount=1):
        self.counts[key] = self.counts.get(key, 0) + amount

    @contextmanager
    def measure(self, phase, **details):
        start = time.perf_counter()
        event = {"phase": phase, "started_utc": utc_now(), **details}
        try:
            yield event
            event["status"] = "ok"
        except Exception as exc:
            event["status"] = "error"
            event["error"] = f"{type(exc).__name__}: {exc}"
            raise
        finally:
            event["elapsed_seconds"] = time.perf_counter() - start
            event["finished_utc"] = utc_now()
            event["process_peak_rss_bytes"] = peak_rss_bytes()
            self.events.append(event)

    def report(self):
        return {"schema": "minecraft.asset_master.metrics.v1",
                "generated_utc": utc_now(), "events": self.events,
                "counts": self.counts,
                "credit_usage": None,
                "before_after_render_seconds": None,
                "visual_quality_improvement": None,
                "note": "Null means unmeasured; RSS is process peak, not asset-exclusive memory."}

    def save(self, path):
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(self.report(), indent=2) + "\n", encoding="utf-8")

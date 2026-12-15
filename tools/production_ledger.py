"""Append actual production events; unobserved usage remains explicitly unknown."""
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import resource
import shutil
import time

ROOT = Path(__file__).resolve().parents[1]


def utc_now():
    return datetime.now(timezone.utc).isoformat(timespec='seconds')


def append(log, **event):
    assert log in ('PRODUCTION_TIMELINE','AGENT_ACTIVITY','RENDER_METRICS','ERROR_AND_RECOVERY')
    event.setdefault('recorded_at', utc_now())
    with (ROOT/f'{log}.jsonl').open('a') as f:
        f.write(json.dumps(event,ensure_ascii=False,separators=(',',':'))+'\n')
    return event


def runtime_snapshot():
    d = shutil.disk_usage(ROOT)
    return {'cpu_count':os.cpu_count(),'peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
            'disk_total_bytes':d.total,'disk_free_bytes':d.free,'credits':'NOT_AVAILABLE',
            'gpu':'NOT_MEASURED','host_scope':'current_process_and_filesystem'}

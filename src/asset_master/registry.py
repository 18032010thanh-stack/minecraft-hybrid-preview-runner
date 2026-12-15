"""Rights are evidenced declarations, separate from successful file parsing."""
from __future__ import annotations
from dataclasses import asdict, dataclass, field
import json
from pathlib import Path
from .errors import RightsError
from .metrics import utc_now


@dataclass
class Rights:
    source: str
    license: str = "UNVERIFIED"
    evidence_url: str | None = None
    evidence_checked_utc: str | None = None
    use_in_render: bool | None = None
    redistribute_original: bool | None = None
    redistribute_derivative_asset: bool | None = None
    attribution: str | None = None
    notes: str = "Archive possession does not establish permission."

    def require(self, operation):
        fields = {"render": "use_in_render", "publish_original": "redistribute_original",
                  "publish_derived_asset": "redistribute_derivative_asset"}
        if operation not in fields:
            raise ValueError(operation)
        if getattr(self, fields[operation]) is not True or not self.evidence_url or not self.evidence_checked_utc:
            raise RightsError(f"Rights not verified for {operation}: {self.source}")


class AssetRegistry:
    def __init__(self):
        self.entries = {}

    def add(self, asset_id, *, source_path, source_sha256, version, rights,
            dependencies=(), converted_paths=(), status="selected_not_render_verified"):
        if not isinstance(rights, Rights):
            raise TypeError("rights must be an explicit Rights declaration")
        self.entries[asset_id] = {"source_path": source_path, "source_sha256": source_sha256,
                                  "version": version, "rights": asdict(rights),
                                  "dependencies": list(dependencies),
                                  "converted_paths": list(converted_paths), "status": status,
                                  "recorded_utc": utc_now()}

    def manifest_for_publication(self):
        """Reject an entire publication request if any declared source is unclear."""
        for entry in self.entries.values():
            Rights(**entry["rights"]).require("publish_derived_asset")
        return self.to_dict()

    def to_dict(self):
        return {"schema": "minecraft.asset_registry.v1", "assets": self.entries}

    def save(self, path):
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(self.to_dict(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

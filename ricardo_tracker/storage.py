"""Persist which listings we have already seen, so we only alert on new ones."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path


class State:
    def __init__(self, path: str):
        self.path = Path(path)
        self._seen: dict[str, dict] = {}
        if self.path.exists():
            try:
                self._seen = json.loads(self.path.read_text())
            except (json.JSONDecodeError, ValueError):
                self._seen = {}

    def is_new(self, listing_id: str) -> bool:
        return listing_id not in self._seen

    def mark_seen(self, listing_id: str) -> None:
        now = datetime.now(timezone.utc).isoformat(timespec="seconds")
        entry = self._seen.get(listing_id)
        if entry is None:
            self._seen[listing_id] = {"first_seen": now, "last_seen": now}
        else:
            entry["last_seen"] = now

    def save(self) -> None:
        self.path.write_text(json.dumps(self._seen, indent=2))

"""Optional in-memory event log and CSV export."""
from __future__ import annotations
import csv
from datetime import datetime, timezone


class EventLog:
    def __init__(self):
        self.events = []
        self.active_ids = set()
        self.total = 0

    def update(self, objects, expired, enabled):
        now = datetime.now(timezone.utc).isoformat(timespec='seconds')
        current = {obj['id'] for obj in objects}
        new = current - self.active_ids
        self.total += len(new)
        if enabled:
            for obj in objects:
                if obj['id'] in new:
                    self.events.append({'timestamp': now, 'event': 'entered', 'id': obj['id'], 'class': obj['class'], 'duration_seconds': 0})
            for item in expired:
                self.events.append({'timestamp': now, 'event': 'left (timed out)', 'id': item['id'], 'class': item['class'], 'duration_seconds': round(item['duration'], 2)})
        self.active_ids = (self.active_ids | current) - {item['id'] for item in expired}

    def export_csv(self, path):
        with open(path, 'w', newline='', encoding='utf-8-sig') as handle:
            writer = csv.DictWriter(handle, fieldnames=['timestamp', 'event', 'id', 'class', 'duration_seconds'])
            writer.writeheader()
            writer.writerows(self.events)

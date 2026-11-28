"""Motion analysis from tracked bounding-box centres in image coordinates."""
from __future__ import annotations
from collections import defaultdict, deque
from datetime import datetime, timezone
from math import hypot
import time


class Movement:
    def __init__(self, trail_length=40, stale_seconds=10.0):
        self.trails = defaultdict(lambda: deque(maxlen=trail_length))
        self.first_seen = {}
        self.last_seen = {}
        self.first_utc = {}
        self.labels = {}
        self.stale_seconds = stale_seconds

    def update(self, objects, now=None):
        now = time.monotonic() if now is None else now
        observed = set()
        for obj in objects:
            tid = obj['id']
            observed.add(tid)
            x1, y1, x2, y2 = obj['bbox']
            centre = ((x1+x2)//2, (y1+y2)//2)
            if tid not in self.first_seen:
                self.first_seen[tid] = now
                self.first_utc[tid] = datetime.now(timezone.utc).isoformat(timespec='seconds')
            self.last_seen[tid] = now
            self.labels[tid] = obj['class']
            points = self.trails[tid]
            points.append(centre)
            direction = 'Stationary'
            if len(points) >= 5:
                dx, dy = centre[0]-points[-5][0], centre[1]-points[-5][1]
                if hypot(dx, dy) > 12:
                    direction = ('Right' if dx > 0 else 'Left') if abs(dx) >= abs(dy) else ('Down' if dy > 0 else 'Up')
            obj['direction'] = direction
            obj['duration'] = max(0.0, now - self.first_seen[tid])
            obj['trail'] = list(points)
        ended = []
        for tid in list(self.last_seen):
            if tid not in observed and now - self.last_seen[tid] >= self.stale_seconds:
                ended.append({'id': tid, 'class': self.labels[tid], 'first_seen': self.first_utc[tid], 'duration': max(0, self.last_seen[tid]-self.first_seen[tid])})
                for mapping in (self.trails, self.first_seen, self.first_utc, self.last_seen, self.labels):
                    mapping.pop(tid, None)
        return ended

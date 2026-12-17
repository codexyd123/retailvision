"""Bidirectional finite-gate counting. Geometry uses pixel coordinates (y down)."""
from dataclasses import dataclass
from math import hypot


@dataclass
class Event:
    frame: float
    direction: str
    track_id: int


@dataclass
class State:
    frame: int
    point: tuple[float, float]
    distance: float
    stable_side: int
    candidate: Event | None = None


class Gate:
    def __init__(self, start, end, margin, max_gap):
        self.start = start
        self.end = end
        self.margin = margin
        self.max_gap = max_gap
        dx, dy = end[0] - start[0], end[1] - start[1]
        self.length = hypot(dx, dy)
        if self.length < 1 or margin <= 0 or max_gap < 1:
            raise ValueError("Check line length, margin and max_gap.")
        self.tangent = dx / self.length, dy / self.length
        self.normal = -self.tangent[1], self.tangent[0]
        self.states = {}

    def project(self, point, axis):
        return ((point[0] - self.start[0]) * axis[0]
                + (point[1] - self.start[1]) * axis[1])

    def observe(self, frame, track_id, point):
        """Return an event only after leaving the dead band on the opposite side."""
        distance = self.project(point, self.normal)
        side = 0
        if abs(distance) >= self.margin:
            side = 1 if distance > 0 else -1
        prev = self.states.get(track_id)
        if prev is None or frame - prev.frame > self.max_gap:
            self.states[track_id] = State(frame, point, distance, side)
            return None

        # Keep the actual line intersection while waiting for confirmation.
        # This also rejects tracks that walk around a gate endpoint.
        if (prev.distance >= 0) != (distance >= 0):
            fraction = prev.distance / (prev.distance - distance)
            before = self.project(prev.point, self.tangent)
            after = self.project(point, self.tangent)
            along = before + fraction * (after - before)
            prev.candidate = None
            if 0 <= along <= self.length:
                when = prev.frame + fraction * (frame - prev.frame)
                direction = "IN" if distance > prev.distance else "OUT"
                prev.candidate = Event(when, direction, track_id)

        event = None
        if side:
            if prev.stable_side == -side:
                event = prev.candidate
            prev.stable_side = side
            prev.candidate = None
        prev.frame, prev.point, prev.distance = frame, point, distance
        return event

    def expire(self, frame):
        self.states = {i: state for i, state in self.states.items()
                       if frame - state.frame <= self.max_gap}

"""Shared shape rules for authored PL01 race lines.

A circuit is a closed ring (course[-1] == course[0]). An open course (Sprint,
Drag, downhill Drift) runs lead-in -> start line -> finish line -> run-off; the
start grid stands on the lead-in and the outline (HUD gates) covers only the
start..finish span. Start/finish are stored as points so profiling and the
physical fit may move or lengthen the course without losing them.
"""
import math
import numpy as np
from shapely.geometry import LineString, Point

KINDS = {'Circuit': 1, 'Sprint': 2, 'Drag': 3, 'Drift': 4}
LEAD_M = 42.0     # grid: 5 rows x 7 m behind the start line plus clearance
RUNOFF_M = 70.0   # braking room after the finish line inside the corridor


def is_open(route):
    return bool(route.get('open'))


def shift(p, k, closed):
    if closed:
        return np.roll(p, k, axis=0)
    idx = np.clip(np.arange(len(p)) - k, 0, len(p) - 1)
    return p[idx]


def line_of(points, closed):
    points = [tuple(q) for q in points]
    return LineString(points + [points[0]] if closed else points)


def resample(line, step, closed):
    """Course samples every step metres; a ring repeats its first point."""
    pts = [list(line.interpolate(d).coords[0]) for d in np.arange(0, line.length, step)]
    if closed:
        pts.append(list(line.coords[0]))
    else:
        pts.append(list(line.coords[-1]))
    return pts


def span(route, line):
    """(startM, finishM) along line for an open route."""
    s = line.project(Point(route['startPoint']))
    f = line.project(Point(route['finishPoint']))
    if not (0 < s < f < line.length):
        raise ValueError(f"{route['id']}: start/finish no longer ordered on the course")
    return s, f


def outline(route, line, limit=33, tol=12):
    """Simplified HUD outline: the whole ring, or start..finish of an open course."""
    if is_open(route):
        from shapely.ops import substring
        s, f = span(route, line)
        part = substring(line, s, f)
    else:
        part = line
    while len(part.simplify(tol, preserve_topology=False).coords) > limit and tol < 400:
        tol += 2
    pts = list(part.simplify(tol, preserve_topology=False).coords)
    if is_open(route) and len(pts) < 4:
        # A straight drag simplifies to start+finish; the engine needs >= 3 outline
        # points, and evenly spaced checkpoints keep progress/position updates live.
        pts = [part.interpolate(d).coords[0] for d in np.linspace(0, part.length, 5)]
    return pts, tol

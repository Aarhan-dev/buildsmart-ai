from backend.app.services.vision.detector import Box
from backend.app.services.vision.monitor import Tracker
from backend.app.services.vision.ppe import Worker, in_polygon


def frame(*workers):
    return {"size": (1000, 1000), "workers": [Worker(Box("Person", .9, x, 300, x + 100, 600), {"helmet": {"state": s, "score": .8}}) for x, s in workers]}


def run(tracker, frames):
    return [(i, e.kind, e.category) for i, f in enumerate(frames) for e in tracker.update(f, i + 1.0)]


def test_one_bad_frame_is_ignored():
    assert run(Tracker(3), [frame((100, "present")), frame((100, "missing")), frame((100, "present")), frame((100, "present"))]) == []


def test_confirmed_once_then_only_seen():
    kinds = [k for _, k, _ in run(Tracker(3), [frame((100 + i * 20, "missing")) for i in range(8)])]
    assert kinds == ["new"] + ["seen"] * 5


def test_uncertain_frames_are_not_evidence():
    assert run(Tracker(3), [frame((100, s)) for s in ("missing", "uncertain", "missing", "uncertain", "uncertain")]) == []


def test_two_workers_are_separate():
    assert [k for _, k, _ in run(Tracker(2), [frame((100, "missing"), (600, "missing"))] * 2)] == ["new", "new"]


def test_flicker_is_not_confirmed():
    assert run(Tracker(3), [frame((100, s)) for s in ("missing", "present", "missing", "present", "missing", "present", "present")]) == []


def test_polygon():
    square = [[0.2, 0.2], [0.8, 0.2], [0.8, 0.8], [0.2, 0.8]]
    assert in_polygon(0.5, 0.5, square) and not in_polygon(0.9, 0.5, square)

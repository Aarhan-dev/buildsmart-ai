from backend.app.services.vision.detector import Box
from backend.app.services.vision.monitor import Tracker, analyse, assessment, public_workers, short
from backend.app.services.vision.ppe import Worker, in_polygon, people


def item(state, required=True, reason=None):
    return {"state": state, "score": .8, "reason": reason or ("hidden" if state == "uncertain" else None), "required": required}


def frame(*workers):
    return {"size": (1000, 1000), "workers": [Worker(Box("Person", .9, x, 300, x + 100, 600), {"helmet": item(s)}) for x, s in workers]}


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


def at(tracker, times):
    return [i for i, t in enumerate(times) if any(e.kind == "new" for e in tracker.update(frame((100, "missing")), t))]


def test_a_slow_server_still_confirms():
    """The live server needed 8 to 11 seconds per webcam picture, longer than max_gap."""
    assert at(Tracker(3, max_gap_s=8), [10, 19, 28, 38, 47]) == [3]


def test_a_pause_is_not_a_slow_pace():
    assert at(Tracker(3, max_gap_s=8), [10, 11, 31, 32, 33]) == [4]
    assert at(Tracker(3, max_gap_s=8), [10, 50, 90, 130, 170]) == []


def test_polygon():
    square = [[0.2, 0.2], [0.8, 0.2], [0.8, 0.8], [0.2, 0.8]]
    assert in_polygon(0.5, 0.5, square) and not in_polygon(0.9, 0.5, square)


def test_missing_must_be_seen_in_a_row():
    """Two sightings, then a frame that shows the helmet: the count starts again."""
    states = ("missing", "missing", "present", "missing", "missing", "missing", "missing")
    assert [i for i, k, _ in run(Tracker(3), [frame((100, s)) for s in states]) if k == "new"] == [5]


def test_confirmed_possible_uncertain_and_compliant_are_told_apart():
    tracker, seen = Tracker(3), []
    for i, s in enumerate(("missing", "missing", "missing", "uncertain", "present")):
        f = frame((100, s)); tracker.update(f, i + 1.0); seen.append(public_workers(f)[0]["assessment"])
    assert seen == ["possible", "possible", "confirmed", "confirmed", "compliant"]
    assert assessment(frame((100, "uncertain"))["workers"][0]) == "uncertain"


def test_what_the_project_does_not_require_is_shown_but_never_reported():
    w = Worker(Box("Person", .9, 100, 300, 200, 600), {"helmet": item("present"), "gloves": item("missing", required=False)})
    f = {"size": (1000, 1000), "workers": [w]}
    assert run(Tracker(2), [f] * 4) == [] and public_workers(f)[0]["assessment"] == "compliant"
    assert short(f)[0][5:] == [1, "o", None, {"helmet": "p80", "gloves": "m80-"}]


def test_one_person_is_not_counted_twice():
    rule = {"show": .35, "judge": .5, "overlap": .6, "contain": .85}
    whole, upper, other = Box("Person", .9, 100, 100, 200, 500), Box("Person", .6, 105, 105, 195, 260), Box("Person", .7, 400, 100, 500, 500)
    assert people([whole, other, upper], rule) == [whole, other]


def test_a_dark_picture_raises_nothing():
    from PIL import Image
    from backend.tests.test_safety import SITE
    result = analyse(Image.open(SITE).convert("RGB").point(lambda v: v // 12), None, ["helmet", "vest"])
    assert result["too_dark"] and not any(w["findings"] for w in public_workers(result))

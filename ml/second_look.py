"""
Everything the decision layer needs, once per picture: detector boxes, kept people, what the second network says about
each of them, and the reviewed truth. Shared by calibration and evaluation, so both see exactly what the app sees.
"""
import json
import pickle
from pathlib import Path

from common import ROOT, samples, worker_truth
from workers import construction
from backend.app.services.vision.checker import Checker
from backend.app.services.vision.detector import Box, Detector


def export(runs: list[Path], out: Path, flip=False, weights="backend/app/models/weights/best.pt"):
    """One file for the app. Several runs (and the mirrored crop) are averaged inside it."""
    import torch
    from train_checker import SIZE, Checker as Net

    class Together(torch.nn.Module):
        def __init__(self):
            super().__init__()
            self.nets = torch.nn.ModuleList()
            for run in runs:
                net = Net(weights); net.load_state_dict(torch.load(run / "best.pt", map_location="cpu")); self.nets.append(net)

        def forward(self, x):
            y = [net(x).log_softmax(-1) for net in self.nets]
            if flip:
                y += [net(x.flip(3)).log_softmax(-1) for net in self.nets]
            return torch.stack(y).mean(0)

    net = Together().eval()
    out.mkdir(parents=True, exist_ok=True)
    torch.onnx.export(net, torch.zeros(2, 3, SIZE, SIZE), str(out / "checker.onnx"), input_names=["crops"], output_names=["states"],
                      dynamic_axes={"crops": {0: "n"}, "states": {0: "n"}}, opset_version=17, dynamo=False)


def truth_of(data: Path, split: str):
    if data.name == "construction-ppe":
        yield from construction(data, split)
    else:
        for name, image, truth in samples(data, split):
            yield name, image, truth, worker_truth(truth)


def seen(det: Detector, checker: Checker, data: Path, split: str, cache: Path, change=None, tag="") -> list[dict]:
    """[{name, size, boxes, looks: {index of person box: answers}, people: [(box, {item: state})]}]"""
    f = cache / f"{data.name}-{split}{tag}.pkl"
    if f.exists():
        return pickle.loads(f.read_bytes())
    rows = []
    for name, image, truth, people in truth_of(data, split):
        image = change(image) if change else image
        boxes = det.detect(image)
        persons = [k for k, b in enumerate(boxes) if b.label == "Person" and b.score >= .25 and b.h >= 24]
        looks = dict(zip(persons, checker.look(image, [boxes[k] for k in persons])))
        rows.append({"name": name, "size": image.size, "boxes": boxes, "looks": looks, "people": people, "truth": truth})
    cache.mkdir(parents=True, exist_ok=True)
    f.write_bytes(pickle.dumps(rows))
    return rows


def second_reading(rows: list[dict], split: str) -> list[dict]:
    """The same pictures with the labels of the blind second reading (ml/labels/construction-ppe-second-reading.json)."""
    read = json.loads((ROOT / "ml/labels/construction-ppe-second-reading.json").read_text())["labels"][split]
    out = []
    for r in rows:
        people = []
        for k, (person, state) in enumerate(r["people"]):
            again = read.get(r["name"], {}).get(str(k))
            people.append((person, {i: s for i, s in again.items() if s != "undecided"} if again else state))
        out.append(r | {"people": people})
    return out

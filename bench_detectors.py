"""P0.2 detector choice. Run: uv run python scripts/bench_detectors.py  (--cached reuses saved detections)

Scores parcel and person detectors against scripts/p02_labels.json (22 frames, 11 NVIDIA clips, t=15 s and 45 s).
Settings are tuned on Warehouse_026 (dev) only, then applied unchanged to Warehouse_027 (test).
Parcels are scored only inside one labelled zone per camera. Outputs go to data/out/bench/p02/."""
import json, subprocess, sys, time
from itertools import product
from pathlib import Path

import cv2
import numpy as np
import torch
from PIL import Image
from torchvision.ops import nms
from transformers import (AutoImageProcessor, AutoModelForObjectDetection,
                          AutoModelForZeroShotObjectDetection, AutoProcessor)

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data/out/bench/p02"
LABELS = json.loads((ROOT / "scripts/p02_labels.json").read_text())
FLOOR = 0.05  # lowest score kept, so thresholds can be swept without re-running models
TILES = [(x, y, x + 1100, y + 620) for y in (0, 460) for x in (0, 820)]


def frames():
    images = {}
    for name in LABELS:
        path = OUT / "frames" / f"{name}.jpg"
        if not path.exists():
            warehouse, camera, second = name.split("_")
            clip = ROOT / f"data/raw/nvidia/Warehouse_{warehouse}/Camera_000{camera}.mp4"
            path.parent.mkdir(parents=True, exist_ok=True)
            subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-ss", second, "-i", str(clip),
                            "-frames:v", "1", "-q:v", "2", str(path)], check=True)
        images[name] = Image.open(path).convert("RGB")
    return images


def open_vocab(model_id, kind):
    processor = AutoProcessor.from_pretrained(model_id)
    model = AutoModelForZeroShotObjectDetection.from_pretrained(model_id).to("mps").eval()
    text = "a cardboard box. a person." if kind == "gdino" else [["a cardboard box", "a person"]]

    def detect(image):
        inputs = processor(images=image, text=text, return_tensors="pt").to("mps")
        with torch.no_grad():
            output = model(**inputs)
        size = [image.size[::-1]]
        if kind == "gdino":
            r = processor.post_process_grounded_object_detection(
                output, inputs["input_ids"], threshold=FLOOR, text_threshold=FLOOR, target_sizes=size)[0]
            names = r.get("text_labels", r.get("labels"))
        else:
            r = processor.post_process_grounded_object_detection(output, threshold=FLOOR, target_sizes=size)[0]
            names = [text[0][int(i)] for i in r["labels"]]
        return [(box, score, "person" if "person" in n else "parcel")
                for box, score, n in zip(r["boxes"].tolist(), r["scores"].tolist(), names)
                if "person" in n or "box" in n]
    return detect


def rtdetr(model_id):
    processor = AutoImageProcessor.from_pretrained(model_id)
    model = AutoModelForObjectDetection.from_pretrained(model_id).to("mps").eval()

    def detect(image):
        inputs = processor(images=image, return_tensors="pt").to("mps")
        with torch.no_grad():
            output = model(**inputs)
        r = processor.post_process_object_detection(output, threshold=FLOOR, target_sizes=[image.size[::-1]])[0]
        return [(box, score, "person") for box, score, label in
                zip(r["boxes"].tolist(), r["scores"].tolist(), r["labels"].tolist())
                if model.config.id2label[label] == "person"]
    return detect


def tiled(detect):
    """Full frame plus four overlapping tiles. Tile boxes cut by an inner tile edge are dropped."""
    def run(image):
        found = detect(image)
        width, height = image.size
        for x1, y1, x2, y2 in TILES:
            for box, score, label in detect(image.crop((x1, y1, x2, y2))):
                a, b, c, d = box[0] + x1, box[1] + y1, box[2] + x1, box[3] + y1
                cut = (x1 > 0 and a < x1 + 4) or (y1 > 0 and b < y1 + 4) or \
                      (x2 < width and c > x2 - 4) or (y2 < height and d > y2 - 4)
                if not cut:
                    found.append(([a, b, c, d], score, label))
        return found
    return run


def predict(images):
    models = [("gdino-tiny", lambda: open_vocab("IDEA-Research/grounding-dino-tiny", "gdino")),
              ("owlv2-base", lambda: open_vocab("google/owlv2-base-patch16-ensemble", "owl")),
              ("rtdetr-r18", lambda: rtdetr("PekingU/rtdetr_v2_r18vd"))]
    results = {}
    for model_name, load in models:
        base = load()
        for variant, detect in [(model_name, base), (model_name + "-tiled", tiled(base))]:
            detect(next(iter(images.values())))
            torch.mps.synchronize()
            found, start = {}, time.perf_counter()
            for name, image in images.items():
                found[name] = detect(image)
            torch.mps.synchronize()
            ms = (time.perf_counter() - start) * 1000 / len(images)
            results[variant] = {"ms": ms, "detections": found}
            print(f"{variant}: {ms:.0f} ms/frame", flush=True)
    return results


def area(b):
    return max(0, b[2] - b[0]) * max(0, b[3] - b[1])


def overlap(a, b):
    return area([max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3])])


def keep(detections, label, threshold, nms_iou, max_area):
    chosen = [(b, s) for b, s, l in detections
              if l == label and s >= threshold and area(b) <= max_area * 1920 * 1080]
    if not chosen:
        return []
    index = nms(torch.tensor([b for b, _ in chosen]), torch.tensor([s for _, s in chosen]), nms_iou)
    return [chosen[i] for i in index.tolist()]  # highest score first


def match(boxes, truth, label):
    """Greedy match at IoU 0.5. Returns (true positive, false positive, false negative) box lists."""
    zone = truth["zone"] if label == "parcel" else [0, 0, 1920, 1080]
    wanted, ignore = truth[label], truth[label + "_ignore"]
    used, tp, fp = set(), [], []
    for box, _ in boxes:
        if overlap(box, zone) < 0.5 * area(box):
            continue
        scores = [(overlap(box, t) / (area(box) + area(t) - overlap(box, t)), i)
                  for i, t in enumerate(wanted) if i not in used]
        best, i = max(scores, default=(0, None))
        if best >= 0.5:
            used.add(i)
            tp.append(box)
        elif not any(overlap(box, g) > 0.5 * area(box) for g in ignore):
            fp.append(box)
    return tp, fp, [t for i, t in enumerate(wanted) if i not in used]


def score(found, split, label, settings):
    tp = fp = fn = 0
    for name, truth in LABELS.items():
        if truth["split"] == split:
            a, b, c = match(keep(found[name], label, *settings), truth, label)
            tp, fp, fn = tp + len(a), fp + len(b), fn + len(c)
    precision, recall = tp / max(tp + fp, 1), tp / max(tp + fn, 1)
    return {"precision": precision, "recall": recall, "tp": tp, "fp": fp, "fn": fn,
            "f1": 2 * precision * recall / max(precision + recall, 1e-9)}


def evaluate(results):
    grid = list(product(np.arange(0.06, 0.71, 0.02).round(2).tolist(),
                        (0.3, 0.5, 0.7), (0.03, 0.08, 0.2, 1.0)))
    table = []
    for label in ("parcel", "person"):
        for variant, r in results.items():
            if label == "parcel" and variant.startswith("rtdetr"):
                continue  # COCO model: no carton class
            # The size cap removes rack-sized "parcels". People can be large, so they get no cap.
            options = grid if label == "parcel" else [g for g in grid if g[2] == 1.0]
            settings = max(options, key=lambda g: score(r["detections"], "dev", label, g)["f1"])
            table.append({"label": label, "model": variant, "ms": r["ms"], "settings": settings,
                          "dev": score(r["detections"], "dev", label, settings),
                          "test": score(r["detections"], "test", label, settings)})
    return table


def draw(images, results, table):
    """Test frames with each model's tuned boxes: green correct, red false, yellow missed."""
    for row in table:
        sheet = []
        for name, truth in LABELS.items():
            if truth["split"] != "test" or not name.endswith("_15"):
                continue
            image = cv2.cvtColor(np.array(images[name]), cv2.COLOR_RGB2BGR)
            found = keep(results[row["model"]]["detections"][name], row["label"], *row["settings"])
            for boxes, colour in zip(match(found, truth, row["label"]), ((0, 220, 0), (0, 0, 255), (0, 230, 255))):
                for b in boxes:
                    cv2.rectangle(image, (int(b[0]), int(b[1])), (int(b[2]), int(b[3])), colour, 3)
            if row["label"] == "parcel":
                z = truth["zone"]
                cv2.rectangle(image, tuple(z[:2]), tuple(z[2:]), (255, 255, 255), 1)
            sheet.append(cv2.resize(image, (960, 540)))
        sheet += [np.zeros_like(sheet[0])] * (len(sheet) % 2)
        cv2.imwrite(str(OUT / f"{row['label']}_{row['model']}.jpg"),
                    np.vstack([np.hstack(sheet[i:i + 2]) for i in range(0, len(sheet), 2)]))


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    images = frames()
    cache = OUT / "detections.json"
    if "--cached" in sys.argv and cache.exists():
        results = json.loads(cache.read_text())
    else:
        results = predict(images)
        cache.write_text(json.dumps(results))
    table = evaluate(results)
    (OUT / "results.json").write_text(json.dumps(table, indent=1))
    for row in table:
        d, t = row["dev"], row["test"]
        print(f"{row['label']:6} {row['model']:17} ms={row['ms']:5.0f} thr/nms/maxarea={row['settings']} "
              f"dev P={d['precision']:.2f} R={d['recall']:.2f} | test P={t['precision']:.2f} "
              f"R={t['recall']:.2f} F1={t['f1']:.2f} (tp={t['tp']} fp={t['fp']} fn={t['fn']})")
    draw(images, results, table)

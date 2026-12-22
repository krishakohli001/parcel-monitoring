"""People with RT-DETRv2-r18, parcels with OWLv2 on tiles (D-03). Thresholds from docs/log/P0.2.md."""
from collections.abc import Callable

import cv2
import numpy as np
import torch
from PIL import Image
from torchvision.ops import nms

from krisha.contracts import Detection, Label

Raw = tuple[list[float], float]  # box, score


def pick_device() -> str:
    return "mps" if torch.backends.mps.is_available() else "cuda" if torch.cuda.is_available() else "cpu"


def tiles(width: int, height: int) -> list[tuple[int, int, int, int]]:
    """Four overlapping tiles, 1100x620 on a 1920x1080 frame, scaled for other sizes."""
    w, h = round(width * 1100 / 1920), round(height * 620 / 1080)
    return [(x, y, x + w, y + h) for y in (0, height - h) for x in (0, width - w)]


def tiled(run: Callable[[Image.Image], list[Raw]], image: Image.Image) -> list[Raw]:
    """Full frame plus tiles. A tile box cut by an inner tile edge is dropped."""
    found = run(image)
    width, height = image.size
    for x1, y1, x2, y2 in tiles(width, height):
        for box, score in run(image.crop((x1, y1, x2, y2))):
            a, b, c, d = box[0] + x1, box[1] + y1, box[2] + x1, box[3] + y1
            cut = (x1 > 0 and a < x1 + 4) or (y1 > 0 and b < y1 + 4) or \
                  (x2 < width and c > x2 - 4) or (y2 < height and d > y2 - 4)
            if not cut:
                found.append(([a, b, c, d], score))
    return found


def clean(found: list[Raw], width: int, height: int, floor: float, nms_iou: float,
          max_area: float = 1.0) -> list[Raw]:
    """Clip to the frame, drop weak, empty and oversized boxes, then remove duplicates."""
    boxes = []
    for box, score in found:
        x1, y1 = max(box[0], 0.0), max(box[1], 0.0)
        x2, y2 = min(box[2], float(width)), min(box[3], float(height))
        if score >= floor and x2 > x1 and y2 > y1 and (x2 - x1) * (y2 - y1) <= max_area * width * height:
            boxes.append(([x1, y1, x2, y2], min(float(score), 1.0)))
    if not boxes:
        return []
    kept = nms(torch.tensor([b for b, _ in boxes]), torch.tensor([s for _, s in boxes]), nms_iou)
    return [boxes[i] for i in kept.tolist()]


class _Detector:
    """floor is below the accept threshold so the tracker can use weak boxes to keep a track."""
    label: Label
    floor: float
    nms_iou = 0.3
    max_area = 1.0

    def _find(self, image: Image.Image) -> list[Raw]:
        raise NotImplementedError

    def detect(self, image_bgr: np.ndarray, camera_id: str, frame: int, t: float) -> list[Detection]:
        image = Image.fromarray(cv2.cvtColor(image_bgr, cv2.COLOR_BGR2RGB))
        found = clean(self._find(image), *image.size, self.floor, self.nms_iou, self.max_area)
        return [Detection(camera_id=camera_id, frame=frame, t=t, box=tuple(box), label=self.label, score=score)
                for box, score in found]


class PersonDetector(_Detector):
    label, threshold, floor = "person", 0.32, 0.15

    def __init__(self, model_id: str = "PekingU/rtdetr_v2_r18vd", device: str | None = None):
        from transformers import AutoImageProcessor, AutoModelForObjectDetection
        self.device = device or pick_device()
        self.processor = AutoImageProcessor.from_pretrained(model_id)
        self.model = AutoModelForObjectDetection.from_pretrained(model_id).to(self.device).eval()

    def _find(self, image):
        inputs = self.processor(images=image, return_tensors="pt").to(self.device)
        with torch.no_grad():
            output = self.model(**inputs)
        r = self.processor.post_process_object_detection(output, threshold=self.floor,
                                                         target_sizes=[image.size[::-1]])[0]
        return [(box, score) for box, score, label in
                zip(r["boxes"].tolist(), r["scores"].tolist(), r["labels"].tolist())
                if self.model.config.id2label[label] == "person"]


class ParcelDetector(_Detector):
    label, threshold, floor, max_area = "parcel", 0.12, 0.08, 0.03
    TEXT = [["a cardboard box", "a person"]]  # both queries, as when the threshold was tuned

    def __init__(self, model_id: str = "google/owlv2-base-patch16-ensemble", device: str | None = None):
        from transformers import AutoModelForZeroShotObjectDetection, AutoProcessor
        self.device = device or pick_device()
        self.processor = AutoProcessor.from_pretrained(model_id)
        self.model = AutoModelForZeroShotObjectDetection.from_pretrained(model_id).to(self.device).eval()

    def _run(self, image):
        inputs = self.processor(images=image, text=self.TEXT, return_tensors="pt").to(self.device)
        with torch.no_grad():
            output = self.model(**inputs)
        r = self.processor.post_process_grounded_object_detection(
            output, threshold=self.floor, target_sizes=[image.size[::-1]])[0]
        return [(box, score) for box, score, label in
                zip(r["boxes"].tolist(), r["scores"].tolist(), r["labels"].tolist()) if int(label) == 0]

    def _find(self, image):
        return tiled(self._run, image)

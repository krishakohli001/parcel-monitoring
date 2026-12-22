import json
import shutil
import subprocess

import numpy as np
import pytest

from krisha.clips import clip_event, covering, head_region, pixelate, write_clip
from krisha.contracts import Detection, Event
from krisha.sources import FileSource

pytestmark = pytest.mark.skipif(not shutil.which("ffmpeg"), reason="needs ffmpeg")


class Fake:
    """Sees one person standing at a fixed place."""
    def __init__(self):
        self.calls = 0

    def detect(self, image_bgr, camera_id, frame, t):
        self.calls += 1
        return [Detection(camera_id=camera_id, frame=frame, t=t, box=(100, 40, 160, 220), label="person", score=0.9)]


def noise(seed=0):
    return np.random.default_rng(seed).integers(0, 256, (240, 320, 3), np.uint8)


def test_head_region_upright_and_bent():
    assert head_region((100, 100, 200, 400), 1920, 1080) == (95, 85, 205, 190)
    assert head_region((100, 100, 300, 300), 1920, 1080) == (90, 90, 310, 210)
    assert head_region((-50, -50, -10, -10), 1920, 1080) is None


def test_pixelate_destroys_detail_only_at_the_head():
    image = noise()
    out = pixelate(image, [(100, 40, 160, 220)])
    head, body = (slice(45, 85), slice(105, 155)), (slice(150, 210), slice(105, 155))
    assert out[head].std() < 0.3 * image[head].std()
    assert np.array_equal(out[body], image[body])
    assert np.array_equal(image, noise())  # the input is not changed


def test_every_frame_is_covered(tmp_path):
    images = [(i, i / 10, np.full((240, 320, 3), 0, np.uint8)) for i in range(8)]
    for _, _, image in images:
        image[40:90:2, 100:160] = 255  # stripes where the head is
    path = tmp_path / "a.mp4"
    assert write_clip(path, images, 10, Fake(), "c", every=3) == 8
    for _, _, frame in FileSource(path).frames():
        assert np.diff(frame[50:80, 130].astype(int).mean(axis=1)).std() < 20  # stripes are gone


def test_fake_event_gives_a_playable_clip(tmp_path):
    video = tmp_path / "in.mp4"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc=s=320x240:r=10:d=20",
                    "-pix_fmt", "yuv420p", str(video)], check=True)
    event = Event(run_id="r1", camera_id="nv26-0", type="throw", t_start=8, t_end=9, score=0.5,
                  severity="low", reason="Fake event.")
    detector = Fake()
    done = clip_event(event, video, tmp_path / "out", detector)
    assert done.evidence == [f"r1/nv26-0/clips/{event.event_id}.mp4"] and event.evidence == []
    probe = json.loads(subprocess.run(
        ["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v", "-show_entries",
         "stream=codec_name,pix_fmt,nb_read_frames", "-of", "json", str(tmp_path / "out" / done.evidence[0])],
        capture_output=True, check=True).stdout)["streams"][0]
    assert (probe["codec_name"], probe["pix_fmt"], probe["nb_read_frames"]) == ("h264", "yuv420p", "111")
    assert 37 <= detector.calls <= 38  # every third frame

    start = Event(**event.model_dump() | {"event_id": "early", "t_start": 1, "t_end": 1})
    clip = tmp_path / "out" / clip_event(start, video, tmp_path / "out", Fake()).evidence[0]
    assert len(list(FileSource(clip).frames())) == 61  # cannot go before the start


def test_no_clip_left_behind_on_failure(tmp_path):
    class Broken(Fake):
        def detect(self, *a):
            if self.calls:
                raise RuntimeError("boom")
            return super().detect(*a)

    with pytest.raises(RuntimeError):
        write_clip(tmp_path / "a.mp4", [(i, i / 10, noise(i)) for i in range(9)], 10, Broken(), "c")
    with pytest.raises(ValueError):
        write_clip(tmp_path / "b.mp4", [], 10, Fake(), "c")
    assert list(tmp_path.iterdir()) == []


def test_a_short_miss_in_one_place_is_bridged():
    person, walker = (100, 100, 160, 300), (600, 100, 660, 300)
    samples = [[person, walker]] * 3 + [[]] * 10 + [[person]] * 3
    assert person in covering(samples, 7, hold=20)
    assert walker not in covering(samples, 7, hold=20)  # seen only before, so no trail is left behind
    assert covering(samples, 7, hold=3) == []  # too long a gap to bridge

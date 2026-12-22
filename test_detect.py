from PIL import Image

from krisha.detect import clean, tiled, tiles


def test_tiles_match_the_tuned_layout_and_cover_the_frame():
    assert tiles(1920, 1080) == [(0, 0, 1100, 620), (820, 0, 1920, 620), (0, 460, 1100, 1080), (820, 460, 1920, 1080)]
    assert max(t[2] for t in tiles(2560, 1440)) == 2560


def test_tiled_shifts_boxes_and_drops_cut_ones():
    def run(image):
        if image.size == (1920, 1080):
            return []
        return [([10, 10, 50, 50], 0.9), ([1060, 10, 1100, 50], 0.8)]  # the second touches the right edge
    found = tiled(run, Image.new("RGB", (1920, 1080)))
    assert ([830, 470, 870, 510], 0.9) in found
    assert all(box[2] != 1100 for box, _ in found)


def test_clean_clips_filters_and_dedupes():
    found = [([-5, 0, 50, 50], 0.9), ([0, 0, 50, 50], 0.5), ([60, 60, 200, 200], 0.9), ([70, 70, 80, 80], 0.01)]
    assert clean(found, 100, 100, floor=0.1, nms_iou=0.3, max_area=0.5) == [
        ([0.0, 0.0, 50.0, 50.0], 0.9), ([60, 60, 100.0, 100.0], 0.9)]
    assert clean(found, 100, 100, floor=0.1, nms_iou=0.3, max_area=0.2) == [([60, 60, 100.0, 100.0], 0.9)]

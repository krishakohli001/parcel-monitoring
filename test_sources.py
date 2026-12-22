import shutil
import socket
import subprocess
import threading
import time
from pathlib import Path

import pytest

from krisha.config import load_config
from krisha.sources import FileSource, RTSPSource, open_source, redact

pytestmark = pytest.mark.skipif(not shutil.which("ffmpeg"), reason="needs ffmpeg")
FPS = 20
CLIPS = load_config().cameras


@pytest.fixture(scope="module")
def clip(tmp_path_factory):
    path = tmp_path_factory.mktemp("clip") / "a.mp4"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc=s=160x120:r=30:d=1",
                    "-pix_fmt", "yuv420p", str(path)], check=True)
    return path


def test_file_frame_times(clip):
    frames = list(FileSource(clip).frames())
    assert [i for i, _, _ in frames] == list(range(30))
    assert [t for _, t, _ in frames] == pytest.approx([i / 30 for i in range(30)], abs=1e-3)


def test_file_realtime_takes_as_long_as_the_clip(clip):
    start = time.monotonic()
    assert len(list(FileSource(clip, realtime=True).frames())) == 30
    assert 0.95 < time.monotonic() - start < 2.0


@pytest.mark.parametrize("camera", CLIPS, ids=[c.id for c in CLIPS])
def test_real_clip_frame_times(camera):
    if not Path(camera.source).exists():
        pytest.skip("data/ is not versioned")
    count = 0
    for index, t, image in FileSource(camera.source).frames():
        assert index == count and abs(t - index / 30) < 1e-3 and image.shape == (1080, 1920, 3)
        count += 1
    assert count == 1800


def test_missing_file_raises(tmp_path):
    with pytest.raises(OSError):
        next(FileSource(tmp_path / "no.mp4").frames())


def test_open_source_and_redaction():
    assert isinstance(open_source("a.mp4"), FileSource)
    assert isinstance(open_source("rtsp://host/x"), RTSPSource)
    assert redact("rtsp://admin:p@ss@10.0.0.2/x") == "rtsp://***@10.0.0.2/x"


class RTSPServer:
    """Just enough RTSP (RTP over TCP) to serve one live ffmpeg H.264 stream and cut it on demand.
    Frame N is a flat grey of level N % 200, so a received frame tells us when it was made."""

    SDP = ("v=0\r\no=- 0 0 IN IP4 127.0.0.1\r\ns=t\r\nt=0 0\r\nm=video 0 RTP/AVP 96\r\n"
           "a=rtpmap:96 H264/90000\r\na=fmtp:96 packetization-mode=1\r\na=control:trackID=0\r\n")

    def __init__(self):
        self.listener = socket.create_server(("127.0.0.1", 0))
        self.url = f"rtsp://127.0.0.1:{self.listener.getsockname()[1]}/live"
        self.clients = []
        self.started = 0.0
        threading.Thread(target=self._accept, daemon=True).start()

    def cut(self):
        for client in self.clients:
            try:
                client.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
        self.clients.clear()

    def close(self):
        self.listener.close()
        self.cut()

    def _accept(self):
        while True:
            try:
                client, _ = self.listener.accept()
            except OSError:
                return
            self.clients.append(client)
            threading.Thread(target=self._serve, args=(client,), daemon=True).start()

    def _serve(self, client):
        buffer = b""
        try:
            while True:
                while b"\r\n\r\n" not in buffer:
                    data = client.recv(4096)
                    if not data:
                        return
                    buffer += data
                request, buffer = buffer.split(b"\r\n\r\n", 1)
                lines = request.decode().split("\r\n")
                method = lines[0].split()[0]
                cseq = next(line.split(":")[1].strip() for line in lines if line.lower().startswith("cseq"))
                headers, body = [f"CSeq: {cseq}", "Session: 1"], ""
                if method == "OPTIONS":
                    headers.append("Public: OPTIONS, DESCRIBE, SETUP, PLAY, TEARDOWN")
                elif method == "DESCRIBE":
                    body = self.SDP
                    headers += [f"Content-Base: {self.url}/", "Content-Type: application/sdp",
                                f"Content-Length: {len(body)}"]
                elif method == "SETUP":
                    headers.append("Transport: RTP/AVP/TCP;unicast;interleaved=0-1")
                client.sendall(("RTSP/1.0 200 OK\r\n" + "\r\n".join(headers) + "\r\n\r\n" + body).encode())
                if method == "PLAY":
                    return self._stream(client)
        except OSError:
            pass

    def _stream(self, client):
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as udp:
            udp.bind(("127.0.0.1", 0))
            udp.settimeout(5)
            ffmpeg = subprocess.Popen(
                ["ffmpeg", "-loglevel", "error", "-re", "-f", "lavfi", "-i",
                 f"color=s=320x240:r={FPS},format=gray,geq=lum='16+mod(N\\,200)'", "-pix_fmt", "yuv420p",
                 "-c:v", "libx264", "-preset", "ultrafast", "-tune", "zerolatency", "-g", "10",
                 "-x264-params", "repeat-headers=1", "-payload_type", "96", "-f", "rtp",
                 f"rtp://127.0.0.1:{udp.getsockname()[1]}?pkt_size=1200"], stdout=subprocess.DEVNULL)
            try:
                first = True
                while True:
                    packet = udp.recv(65535)
                    if first:
                        self.started, first = time.monotonic(), False
                    client.sendall(b"$\x00" + len(packet).to_bytes(2, "big") + packet)
            except OSError:
                pass
            finally:
                ffmpeg.kill()
                ffmpeg.wait()


@pytest.fixture
def server():
    server = RTSPServer()
    yield server
    server.close()


def frame_number(image):
    return image.mean() * 219 / 255  # undo the video's limited-range brightness


def test_rtsp_survives_forced_disconnect(server):
    with RTSPSource(server.url, timeout=3) as source:
        frames = source.frames()
        before = [next(frames) for _ in range(20)]
        server.cut()
        after = next(f for f in frames if source.reconnects == 1)
        more = []
        for _ in range(20):
            more.append(next(frames))
            assert more[-1][1] <= time.time() + 0.05  # never stamped in the future
    assert source.reconnects == 1
    seen = before + [after] + more
    assert all(a[0] < b[0] and a[1] < b[1] for a, b in zip(seen, seen[1:]))
    assert abs(more[-1][1] - time.time()) < 2  # t is Unix time


def test_rtsp_drops_old_frames_instead_of_queueing(server):
    with RTSPSource(server.url, timeout=3) as source:
        frames = source.frames()
        for _ in range(10):
            first = next(frames)
        time.sleep(2)
        late = next(frames)
        lag = (time.monotonic() - server.started) - frame_number(late[2]) / FPS
    assert late[0] - first[0] > 1.5 * FPS  # about 2 s of frames arrived and were skipped
    assert lag < 0.7  # and the one delivered is current


def test_close_ends_iteration_even_when_the_stream_is_down():
    source = RTSPSource("rtsp://127.0.0.1:9/none", timeout=1)
    result = []
    consumer = threading.Thread(target=lambda: result.extend(source.frames()), daemon=True)
    consumer.start()
    time.sleep(0.5)
    source.close()
    consumer.join(3)
    assert not consumer.is_alive() and result == []

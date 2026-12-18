"""Frames + narration WAV -> MP4 (H.264 + AAC) with ffmpeg.

ffmpeg is found in this order: yapreel.export.FFMPEG / the YAPREEL_FFMPEG environment variable, `ffmpeg` on PATH,
then the binary that the imageio-ffmpeg pip package ships (installed with yapreel, so nothing else is needed).

Optional on Windows: backend="videomaker" uses Windows' built-in encoder through the small C# tool in
extras/videomaker (build it yourself with `dotnet build -c Release`, then set YAPREEL_VIDEOMAKER to the exe)."""
import os, shutil, subprocess, tempfile

FFMPEG = os.environ.get("YAPREEL_FFMPEG")
VIDEOMAKER = os.environ.get("YAPREEL_VIDEOMAKER")


def ffmpeg_exe():
    if FFMPEG and os.path.exists(FFMPEG):
        return FFMPEG
    p = shutil.which("ffmpeg")
    if p:
        return p
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception as e:
        raise RuntimeError("ffmpeg not found: pip install imageio-ffmpeg, or install ffmpeg and put it on PATH") from e


def decode_audio(src, dst_wav, sr=None, ch=1):
    """any audio file (mp3, m4a, wav ...) -> 16-bit PCM wav (sr None = keep the rate)"""
    cmd = [ffmpeg_exe(), "-v", "error", "-y", "-i", src, "-ac", str(ch)]
    if sr: cmd += ["-ar", str(sr)]
    subprocess.run(cmd + ["-c:a", "pcm_s16le", dst_wav], check=True)


class FFmpegWriter:
    """write RGB frames (numpy HxWx3 uint8) straight into ffmpeg; close() muxes the narration in."""
    def __init__(self, out_mp4, size, fps, audio_wav, crf=20, preset="medium", audio_bitrate="192k"):
        w, h = size
        self.out = out_mp4
        cmd = [ffmpeg_exe(), "-v", "error", "-y",
               "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (w, h), "-r", str(fps), "-i", "-",
               "-i", audio_wav,
               "-map", "0:v", "-map", "1:a",
               "-c:v", "libx264", "-preset", preset, "-crf", str(crf), "-pix_fmt", "yuv420p", "-movflags", "+faststart",
               "-c:a", "aac", "-b:a", audio_bitrate, "-shortest", out_mp4]
        self.p = subprocess.Popen(cmd, stdin=subprocess.PIPE)

    def write(self, arr):
        self.p.stdin.write(arr.tobytes())

    def close(self):
        self.p.stdin.close()
        if self.p.wait() != 0:
            raise RuntimeError("ffmpeg failed writing " + self.out)


class VideoMakerWriter:
    """Windows only: frames -> MJPG AVI (OpenCV) -> VideoMaker.exe --mux (Windows MediaComposition, H.264/AAC)."""
    def __init__(self, out_mp4, size, fps, audio_wav, **_):
        import cv2
        if not (VIDEOMAKER and os.path.exists(VIDEOMAKER)):
            raise RuntimeError("set YAPREEL_VIDEOMAKER to VideoMaker.exe (see extras/videomaker)")
        self.cv2, self.out, self.size, self.audio = cv2, out_mp4, size, audio_wav
        self.avi = os.path.join(tempfile.gettempdir(), "yapreel_%d.avi" % os.getpid())
        self.vw = cv2.VideoWriter(self.avi, cv2.VideoWriter_fourcc(*"MJPG"), fps, size)
        self.vw.set(cv2.VIDEOWRITER_PROP_QUALITY, 92)

    def write(self, arr):
        self.vw.write(self.cv2.cvtColor(arr, self.cv2.COLOR_RGB2BGR))

    def close(self):
        self.vw.release()
        w, h = self.size
        subprocess.run([VIDEOMAKER, "--mux", self.avi, self.audio, self.out, str(w), str(h), "8000000"], check=True)
        os.remove(self.avi)


def writer(out_mp4, size, fps, audio_wav, backend="ffmpeg", **kw):
    if backend == "videomaker":
        return VideoMakerWriter(out_mp4, size, fps, audio_wav, **kw)
    return FFmpegWriter(out_mp4, size, fps, audio_wav, **kw)

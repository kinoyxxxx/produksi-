#!/usr/bin/env python3
"""UJI ROUTE RENDER — Fun Live long-form via GitHub Actions.

Meniru rantai render produksi (render_long.py / render244.py) pada skala
kecil: 1920x1080 @24fps, total 649 frame (~27,0 dtk):
  frame pembuka statis 29 frame (hard cut) -> 4 klip crossfade 6 frame
  -> grade: eq saturation 1.10 + lut3d (teal-gold) + vignette overlay
     + grain noise=alls=5:allf=t + watermark drawtext 'FUN LIVE'
  -> trim -> setpts -> subtitles (ASS karaoke Poppins ExtraBold)
     (URUTAN WAJIB: trim -> setpts -> subtitles, pelajaran V216)
  -> mux audio bed yang di-loudnorm dua pass (I=-15 / TP=-2).

Pure stdlib: hanya memanggil ffmpeg/ffprobe. Output ke output/:
  funlive-render-test.mp4, video-only.mp4, audio-norm.m4a,
  probe.json, render-log.txt, still-03s.jpg, still-14s.jpg.
"""
import json, os, re, subprocess, sys, time

ROOT = os.path.dirname(os.path.abspath(__file__))
os.chdir(ROOT)
A = os.path.join(ROOT, "assets")
OUT = os.path.join(ROOT, "output")
os.makedirs(OUT, exist_ok=True)

W, H, FPS, XF = 1920, 1080, 24, 6
OPEN_FRAMES = 29
CLIP_FRAMES = [168, 156, 156, 158]
BODY_FRAMES = sum(CLIP_FRAMES) - XF * (len(CLIP_FRAMES) - 1)   # 620
TOTAL_FRAMES = OPEN_FRAMES + BODY_FRAMES                       # 649
TOTAL_DUR = TOTAL_FRAMES / FPS                                 # 27.0417
ENC = ["-c:v", "libx264", "-crf", "26", "-preset", "medium", "-pix_fmt", "yuv420p"]

LOG = open(os.path.join(OUT, "render-log.txt"), "w", buffering=1)
T0 = time.time()

def log(*a):
    s = " ".join(str(x) for x in a)
    print(s, flush=True)
    LOG.write(s + "\n")

def run(cmd, logfile=None):
    t = time.time()
    p = subprocess.run(cmd, capture_output=True, text=True)
    if logfile:
        open(logfile, "w").write(p.stdout + "\n" + p.stderr)
    if p.returncode != 0:
        sys.stderr.write(p.stderr[-2500:])
        raise SystemExit(f"FAILED rc={p.returncode}: {' '.join(cmd[:4])}")
    return time.time() - t, p

FIT = (f"scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,"
       f"crop={W}:{H},fps={FPS},setsar=1,format=yuv420p")

# ---------- 1) VIDEO: buka statis -> xfade -> grade -> subs ----------
fc = [f"[0:v]{FIT},trim=end_frame={OPEN_FRAMES},setpts=N/({FPS}*TB)[open]"]
for i, n in enumerate(CLIP_FRAMES, start=1):
    fc.append(f"[{i}:v]{FIT},trim=end_frame={n},setpts=N/({FPS}*TB)[c{i}]")
# offset xfade = (kumulatif frame sebelum klip berikutnya - XF) / FPS - XF/FPS
cum = CLIP_FRAMES[0]
prev = "c1"
for i in range(2, len(CLIP_FRAMES) + 1):
    off = cum / FPS - XF / FPS
    fc.append(f"[{prev}][c{i}]xfade=transition=fade:duration={XF/FPS}:offset={off}[x{i}]")
    cum += CLIP_FRAMES[i - 1] - XF
    prev = f"x{i}"
fc.append(f"[open][{prev}]concat=n=2:v=1:a=0[cat]")
fc.append(f"[cat]eq=saturation=1.10,lut3d=file=assets/lut-tealgold.cube[grd]")
fc.append(f"[5:v]scale={W}:{H},format=rgba[vg]")
fc.append("[grd][vg]overlay=0:0[ovl]")
fc.append("[ovl]noise=alls=5:allf=t[grn]")
fc.append("[grn]drawtext=fontfile=assets/fonts/Poppins-Bold.ttf:"
          "text='FUN LIVE':fontsize=42:fontcolor=white@0.33:"
          "x=w-tw-34:y=h-84[wm]")
fc.append(f"[wm]trim=start_frame=0:end_frame={TOTAL_FRAMES},"
          f"setpts=N/({FPS}*TB),subtitles=assets/subs.ass[vout]")

cmd = ["ffmpeg", "-y", "-v", "error",
       "-loop", "1", "-i", "assets/thumb.jpg",
       "-i", "assets/clips/clip1.mp4", "-i", "assets/clips/clip2.mp4",
       "-i", "assets/clips/clip3.mp4", "-i", "assets/clips/clip4.mp4",
       "-loop", "1", "-i", "assets/vignette.png",
       "-filter_complex", ";".join(fc), "-map", "[vout]",
       "-frames:v", str(TOTAL_FRAMES), *ENC, os.path.join(OUT, "video-only.mp4")]
dt, _ = run(cmd, os.path.join(OUT, "ffmpeg-video.log"))
log(f"[time] video render: {dt:.1f}s")

# ---------- 2) AUDIO: loudnorm dua pass (I=-15 / TP=-2) ----------
_, p1 = run(["ffmpeg", "-i", "assets/audio-bed.mp3",
             "-af", "loudnorm=I=-15:TP=-2:LRA=11:print_format=json",
             "-f", "null", "-"])
m = re.search(r"\{[^}]*\"input_i\"[^}]*\}", p1.stderr, re.S)
if not m:
    raise SystemExit("loudnorm pass1: JSON tidak ditemukan")
meas = json.loads(m.group(0))
ln = ("loudnorm=I=-15:TP=-2:LRA=11:"
      f"measured_I={meas['input_i']}:measured_TP={meas['input_tp']}:"
      f"measured_LRA={meas['input_lra']}:measured_thresh={meas['input_thresh']}:"
      f"offset={meas['target_offset']}:linear=true")
dt, _ = run(["ffmpeg", "-y", "-v", "error", "-i", "assets/audio-bed.mp3",
             "-af", f"{ln},atrim=0:{TOTAL_DUR:.4f},apad=whole_dur={TOTAL_DUR:.4f}",
             "-c:a", "aac", "-b:a", "160k", "-ar", "48000",
             os.path.join(OUT, "audio-norm.m4a")],
            os.path.join(OUT, "ffmpeg-audio.log"))
log(f"[time] audio loudnorm 2-pass: {dt:.1f}s")

# ---------- 3) MUX ----------
dt, _ = run(["ffmpeg", "-y", "-v", "error",
             "-i", os.path.join(OUT, "video-only.mp4"),
             "-i", os.path.join(OUT, "audio-norm.m4a"),
             "-c", "copy", "-movflags", "+faststart",
             os.path.join(OUT, "funlive-render-test.mp4")])
log(f"[time] mux: {dt:.1f}s")

# ---------- 4) VERIFIKASI + STILL ----------
_, pp = run(["ffprobe", "-v", "error", "-show_format", "-show_streams",
             "-of", "json", os.path.join(OUT, "funlive-render-test.mp4")])
probe = json.loads(pp.stdout)
open(os.path.join(OUT, "probe.json"), "w").write(json.dumps(probe, indent=1))
vs = next(s for s in probe["streams"] if s["codec_type"] == "video")
au = next(s for s in probe["streams"] if s["codec_type"] == "audio")
log(f"[probe] video: {vs['width']}x{vs['height']} r_frame_rate={vs['r_frame_rate']} "
    f"codec={vs['codec_name']}")
log(f"[probe] audio: codec={au['codec_name']} sample_rate={au['sample_rate']}")
log(f"[probe] duration: {probe['format']['duration']}s size: {probe['format']['size']} B")
for tsec, name in [(3, "still-03s.jpg"), (14, "still-14s.jpg")]:
    run(["ffmpeg", "-y", "-v", "error", "-ss", str(tsec),
         "-i", os.path.join(OUT, "funlive-render-test.mp4"),
         "-frames:v", "1", "-q:v", "3", os.path.join(OUT, name)])
log(f"[time] TOTAL: {time.time() - T0:.1f}s  target: {TOTAL_FRAMES} frame / {TOTAL_DUR:.2f}s")
log("RENDER TEST SELESAI")

#!/usr/bin/env python3
"""Image pop recipe (/imagepop): 1 to 5 images (logos, app icons, product shots, photos, cut-outs)
pop into a neat row, one at a time, each landing on the word that names it. Equal gaps, a soft
shadow, the clip's own sound.

  python3 imagepop.py INPUT OUTPUT --image FILE@word [--image FILE@word ...] [options]

INPUT is a video (portrait or wide) or a voiceover (wav, mp3, m4a...).
  - Video: the page cuts in at the start of the phrase, the images pop in on their words, and the
    page cuts back to the video at the end of the sentence. Everything else is the video as it was.
  - Voiceover: the output is just the moment (page + images + the voice), ready to drop in an edit.

Each image:  --image pic.png@technical       lands on the first "technical" (after the previous image's word)
             --image pic.png@"editing apps"  lands on the first word of that phrase
             --image pic.png@so#2            the second "so"
             --image pic.png@4.32            at 4.32 s exactly (no transcript needed for this one)
(--logo works the same as --image.)
A PNG with a see-through background is best. A square picture with no see-through parts gets
rounded corners, like an app icon (--corner 0 keeps it square). Any other shape keeps its own shape.

  --bg page          the page behind the images: page (warm cream paper with fine grain, default),
                     video (the images sit over the video itself), a colour (#F6EFE0, with the same
                     fine grain), or a picture of a real paper texture (best: the user's own file)
  --y 0.45           where the row sits, as a share of the height (default: 0.435 wide, 0.45 portrait,
                     0.64 portrait over video, 0.62 wide over video)
  --size 0.315       image size as a share of the frame's short side (shrunk to fit the row if needed)
  --gap 0.32         gap between images as a share of the image size
  --margin           side margin, share of the width (default 0.08 wide, 0.12 portrait: clear of app buttons)
  --tilt 5           how far each image is turned as it arrives, in degrees (it straightens as it lands; 0 = none)
  --corner 0.22      rounding for square pictures with no see-through parts (0 = square)
  --shadow 0.28      strength of the soft warm shadow (0 = none)
  --push 0.04        a slow push in on the page (0 = still); never on the video
  --steps 0          12 = stop-motion: the motion moves in held steps, 12 a second (0 = smooth, default)
  --from / --to      when the moment starts and ends: seconds, or a word (default: start of the first
                     image's phrase, end of the last image's sentence)
  --shape tall       voiceover only: tall (1080x1920, default) or wide (1920x1080)
  --hint "words"     words or names you expect, so they're heard right (brand names!)
  --language es      the spoken language (default: detected)
  --words FILE       use a word-timing JSON instead of transcribing (fix spellings in it and rerun)
  --still 2.0        one PNG frame at 2.0 s (fast; it still transcribes)
  --rough            fast low-quality video (half size)
  --start 0 / --length 8   only make part of the input

Transcription uses faster-whisper (free, offline once its model is on the computer; ask the user
before the first download, then pass --allow-download). Word times are snapped to the start of the
sound of each word, so an image never lands early.
"""
import argparse, json, math, os, re, shlex, shutil, subprocess, sys, wave

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # find media.py/speech.py even in isolated mode
from PIL import Image, ImageDraw, ImageFilter, ImageColor
from media import (safe_output, temp_dir, prepare_video, frame_rate, probe, video_stream, load_image,
                   COLOR_TAGS, RGB_TO_YUV, AUDIO_MAP, IMAGE_EXT)

try:
    import numpy as np
except ImportError:
    raise SystemExit("numpy is needed. Ask the user, then run: "
                     f"{sys.executable} -m pip install numpy   (or: check_setup.py --install numpy)")

AUDIO_EXT = (".wav", ".mp3", ".m4a", ".aac", ".flac", ".ogg", ".opus", ".aif", ".aiff", ".caf")
PAGE = (246, 239, 224)                  # warm cream
SHADOW_RGB = (90, 60, 30)               # warm brown, so the shadow belongs to the paper
TILTS = [-1.0, 0.8, -0.8, 1.0, -0.6]    # each image turns a different way as it arrives

# ---------- motion ----------
# The pop, as shares of the image size and seconds:
RISE = 0.56        # starts this far below its place
TRAVEL = 0.9       # the rise lands in 0.9 s: very fast at once, then a long soft landing
FADE = 0.1         # it appears in 3 frames
BLUR = 0.035       # starts this blurred
BLUR_CLEAR = 0.33  # sharp after a third of a second
SETTLE = 1.6       # tilt and size finish long after it has landed
START_SCALE = 0.86


def clamp(p):
    return 0.0 if p <= 0 else 1.0 if p >= 1 else p


def bezier(x1, y1, x2, y2):
    def f(p):
        p = clamp(p)
        if p in (0.0, 1.0):
            return p
        lo, hi = 0.0, 1.0
        for _ in range(40):   # solve x(u) = p, then return y(u)
            u = (lo + hi) / 2
            x = 3 * (1 - u) ** 2 * u * x1 + 3 * (1 - u) * u * u * x2 + u ** 3
            lo, hi = (u, hi) if x < p else (lo, u)
        u = (lo + hi) / 2
        return 3 * (1 - u) ** 2 * u * y1 + 3 * (1 - u) * u * u * y2 + u ** 3
    return f


ARRIVE = bezier(0.02, 0, 0.06, 1)        # fast at once, then a very long soft landing
GLIDE = bezier(0.65, 0, 0.33, 1)         # the slow push


def land(p):
    return 1 - (1 - clamp(p)) ** 4


def pop_state(tau):
    """Where an image is, tau seconds after its word."""
    late = land(tau / SETTLE)
    return {"opacity": clamp(tau / FADE), "y": RISE * (1 - ARRIVE(tau / TRAVEL)),
            "blur": BLUR * (1 - land(tau / BLUR_CLEAR)), "turn": 1 - late,
            "scale": START_SCALE + (1 - START_SCALE) * late}


# ---------- files ----------

def even(n):
    n = int(round(n)); return max(2, n - (n % 2))


def is_audio(path, info):
    if path.lower().endswith(AUDIO_EXT):
        return True
    v = video_stream(info)
    return v is None or v.get("codec_name") in ("mjpeg", "png")   # cover art only


def display_size(info):
    s = video_stream(info)
    w, h, rot = s["width"], s["height"], 0
    for d in s.get("side_data_list", []):
        if "rotation" in d:
            rot = int(float(d["rotation"] or 0))
    return (h, w) if abs(rot) % 180 == 90 else (w, h)


def duration(info):
    try:
        return float(info["format"]["duration"])
    except (KeyError, ValueError):
        return 0.0


def has_audio(info):
    return any(s.get("codec_type") == "audio" for s in info.get("streams", []))


def parse_logo(spec):
    """'file.png@word', 'file.png@"two words"', 'file.png@so#2' or 'file.png@4.32'."""
    m = re.match(r"^(.*?\.(?:png|jpe?g|webp|bmp|tiff?|heic|heif|gif|svg))@(.+)$", spec, re.I)
    if not m:
        raise SystemExit(f'--image "{spec}": write it as FILE@word, e.g. --image pic.png@technical')
    path, target = m.group(1), m.group(2).strip().strip('"\'')
    if path.lower().endswith(".svg"):
        raise SystemExit(f"{path}: SVG can't be read here. Export it as a PNG (with a see-through background) first.")
    if not os.path.exists(path):
        raise SystemExit(f"Can't find the image {path}")
    nth = 1
    if re.search(r"#\d+$", target):
        target, nth = target.rsplit("#", 1)[0], int(target.rsplit("#", 1)[1])
    try:
        return {"path": path, "time": float(target), "target": None, "nth": 1}
    except ValueError:
        return {"path": path, "time": None, "target": target, "nth": nth}


def norm(w):
    return re.sub(r"[^\w']", "", w.lower()).replace("'", "")


# ---------- words ----------

def extract_wav(src, start, length, out):
    cmd = ["ffmpeg", "-v", "error", "-y", "-ss", f"{start:.3f}"] + (["-t", f"{length:.3f}"] if length else [])
    subprocess.run(cmd + ["-i", src, "-map", "0:a:0", "-ac", "1", "-ar", "16000", out], check=True)


def transcribe(wav, start, allow_download, language, hint):
    from speech import Speech
    sp = Speech(wav, language, hint, allow_download)
    return [{"word": w["word"], "start": round(w["start"] + start, 3), "end": round(w["end"] + start, 3)}
            for w in sp.words(wav, True)], sp.language


def load_words(path, start, end):
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    words = data["words"] if isinstance(data, dict) else data
    if isinstance(data, dict) and "span" in data:
        s0, s1 = data["span"]
        if start < s0 - 0.05 or end > s1 + 0.05:
            raise SystemExit(f"{path} only covers {s0:.1f}-{s1:.1f} s, but this needs {start:.1f}-{end:.1f} s. "
                             "Make the still again with the same --start/--length, or leave out --words.")
    return words


def loudness(wav):
    """Loudness every 10 ms (16 kHz mono wav)."""
    with wave.open(wav) as w:
        a = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768
    hop = 160
    n = len(a) // hop
    return np.sqrt((a[:n * hop].reshape(n, hop) ** 2).mean(axis=1) + 1e-12)


def onset(rms, t, end, prev_end, span_start):
    """Move a word's start to where its sound really begins (speech-to-text is often 0.1-0.25 s off)."""
    i0 = max(0, int((max(t - 0.2, prev_end - 0.02) - span_start) * 100))
    i1 = min(len(rms), int((min(end, t + 0.3) - span_start) * 100) + 1)
    if i1 - i0 < 3:
        return t
    seg = rms[i0:i1]
    floor = float(np.percentile(rms, 10))
    thr = max(floor * 3, float(seg.max()) * 0.2)
    above = np.nonzero(seg > thr)[0]
    if not len(above):
        return t
    return round(span_start + (i0 + int(above[0])) / 100, 3)


def find_word(words, target, nth, after):
    """Index of the nth match of `target` (one word or a phrase) at or after index `after`."""
    want = [norm(x) for x in target.split() if norm(x)]
    keys = [norm(w["word"]) for w in words]
    seen = 0
    for i in range(after, len(words) - len(want) + 1):
        if keys[i:i + len(want)] == want:
            seen += 1
            if seen == nth:
                return i
    return None


def phrase_start(words, i):
    j = i
    while j > 0 and words[j]["start"] - words[j - 1]["end"] < 0.3 and not re.search(r"[.?!,;:]$", words[j - 1]["word"]):
        j -= 1
    return j


def sentence_end(words, i):
    j = i
    while j + 1 < len(words) and not re.search(r"[.?!]$", words[j]["word"]) and words[j + 1]["start"] - words[j]["end"] < 0.45:
        j += 1
    return j


def at_time(spec, words, default, after=0):
    if spec is None:
        return default
    try:
        return float(spec)
    except ValueError:
        i = find_word(words, spec, 1, after)
        if i is None:
            raise SystemExit(f'"{spec}" isn\'t in the words heard. Use seconds, or a word from the list above.')
        return words[i]["start"]


# ---------- pictures ----------

def page_image(W, H, bg, push):
    """The page behind the images, made a little bigger than the frame so it can be pushed in on."""
    PW, PH = even(W * (1 + push) + 4), even(H * (1 + push) + 4)
    if bg not in ("page",) and os.path.exists(bg):          # their own paper texture
        im = load_image(bg)
        k = max(PW / im.width, PH / im.height)
        im = im.resize((max(PW, round(im.width * k)), max(PH, round(im.height * k))), Image.LANCZOS)
        x, y = (im.width - PW) // 2, (im.height - PH) // 2
        return im.crop((x, y, x + PW, y + PH))
    base = PAGE if bg == "page" else ImageColor.getrgb(bg if bg.startswith("#") or not re.fullmatch(r"[0-9a-fA-F]{6}", bg) else "#" + bg)
    rng = np.random.default_rng(7)
    yy, xx = np.mgrid[0:PH, 0:PW].astype(np.float32)
    s = max(PW, PH)
    img = np.empty((PH, PW, 3), np.float32)
    img[:] = base
    # light falls on the page from the upper left; a warm shade sits low right
    glow = np.exp(-(((xx - 0.34 * PW) / (0.8 * s)) ** 2 + ((yy - 0.30 * PH) / (0.55 * s)) ** 2) * 2.2)[..., None]
    shade = np.exp(-(((xx - 0.70 * PW) / (0.75 * s)) ** 2 + ((yy - 0.78 * PH) / (0.5 * s)) ** 2) * 2.2)[..., None]
    img = img + (np.array([255, 253, 246], np.float32) - img) * glow * 0.75
    img = img + (np.array([214, 186, 150], np.float32) - img) * shade * 0.22
    # soft mottling, like real paper pulp, then fine grain (soft light, about 50% grey)
    small = rng.normal(0, 1, (max(2, PH // 40), max(2, PW // 40))).astype(np.float32)
    mott = np.asarray(Image.fromarray(((small * 40) + 128).clip(0, 255).astype(np.uint8)).resize((PW, PH), Image.BICUBIC),
                      np.float32) / 255 - 0.5
    img = img * (1 + mott[..., None] * 0.035)
    grain = Image.fromarray((rng.normal(128, 38, (PH, PW))).clip(0, 255).astype(np.uint8)).filter(
        ImageFilter.GaussianBlur(max(0.4, W / 1600)))
    g = np.asarray(grain, np.float32)[..., None] / 255
    b = img / 255
    soft = np.where(g < 0.5, 2 * b * g + b * b * (1 - 2 * g), 2 * b * (1 - g) + np.sqrt(b) * (2 * g - 1))
    img = (b + (soft - b) * 0.32) * 255
    return Image.fromarray(img.clip(0, 255).astype(np.uint8), "RGB")


def round_corners(im, r):
    mask = Image.new("L", im.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, im.width - 1, im.height - 1), radius=r, fill=255)
    out = im.convert("RGBA")
    out.putalpha(Image.fromarray(np.minimum(np.asarray(out.getchannel("A")), np.asarray(mask))))
    return out


def logo_sprite(path, box, corner, shadow):
    """The image fitted inside a square of `box` px, with its soft warm shadow, on a padded canvas.
    The shadow travels, turns and blurs with the image."""
    try:
        im = Image.open(path)
        im.load()
        im = im.convert("RGBA")
    except Exception:
        im = load_image(path).convert("RGBA")
    bb = im.getchannel("A").getbbox()
    if bb:
        im = im.crop(bb)                                         # trim empty edges so sizes match
    see_through = np.asarray(im.getchannel("A")).min() < 250
    k = box / max(im.width, im.height)
    im = im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.LANCZOS)
    if not see_through and corner > 0:
        im = round_corners(im, round(corner * min(im.size)))
    pad = round(box * 0.25)
    W, H = im.width + 2 * pad, im.height + 2 * pad
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if shadow > 0:
        a = im.getchannel("A")
        for dy, sigma, strength in ((20 / 340, 12 / 340, 1.0), (3 / 340, 3 / 340, 0.55)):   # one wide and soft, one close
            layer = Image.new("L", (W, H), 0)
            layer.paste(a, (pad, pad + round(dy * box)))
            layer = layer.filter(ImageFilter.GaussianBlur(sigma * box))
            alpha = (np.asarray(layer, np.float32) * shadow * strength).clip(0, 255).astype(np.uint8)
            sh = Image.new("RGBA", (W, H), SHADOW_RGB + (0,))
            sh.putalpha(Image.fromarray(alpha))
            out = Image.alpha_composite(out, sh)
    out.alpha_composite(im, (pad, pad))
    return out


def layout(n, W, H, size, gap, margin, y):
    """Image size and centres: one row, equal gaps, centred."""
    s = size * min(W, H)
    fit = W * (1 - 2 * margin) / (n + (n - 1) * gap)
    s = min(s, fit)
    step = s * (1 + gap)
    x0 = W / 2 - step * (n - 1) / 2
    return s, [(x0 + i * step, y * H) for i in range(n)]


class Painter:
    def __init__(self, logos, W, H, a, page):
        self.W, self.H, self.a, self.page = W, H, a, page
        n = len(logos)
        self.s, self.centres = layout(n, W, H, a.size, a.gap, a.margin, a.y)
        self.sprites = [logo_sprite(l["path"], self.s, a.corner, a.shadow) for l in logos]
        self.lands = [l["land"] for l in logos]
        self.settled = {}

    def logo_layer(self, k, tau, zoom):
        st = pop_state(tau)
        sp = self.sprites[k]
        sc = st["scale"] * zoom
        key = (k, round(zoom, 4))
        if tau >= SETTLE and st["blur"] < 0.01:
            if key not in self.settled:
                self.settled = {kk: v for kk, v in self.settled.items() if kk[0] != k}
                self.settled[key] = sp.resize((max(1, round(sp.width * sc)), max(1, round(sp.height * sc))), Image.LANCZOS)
            im = self.settled[key]
        else:
            im = sp.resize((max(1, round(sp.width * sc)), max(1, round(sp.height * sc))), Image.BICUBIC)
            ang = TILTS[k % len(TILTS)] * self.a.tilt * st["turn"]
            if abs(ang) > 0.02:
                im = im.rotate(ang, resample=Image.BICUBIC, expand=True)
            r = st["blur"] * self.s * zoom
            if r > 0.3:
                im = im.filter(ImageFilter.GaussianBlur(r))
        if st["opacity"] < 1:
            al = (np.asarray(im.getchannel("A"), np.float32) * st["opacity"]).astype(np.uint8)
            im = im.copy(); im.putalpha(Image.fromarray(al))
        return im, st

    def frame(self, t, rel, base=None):
        """t = time on the input clock, rel = seconds since the page came in."""
        a, W, H = self.a, self.W, self.H
        zoom = 1.0
        if base is None:
            zoom = 1 + a.push * GLIDE(rel / 6.6)
            pw, ph = self.page.size          # the page is (1 + push) times the frame: crop in as the push grows
            cw, ch = pw / zoom, ph / zoom
            x0, y0 = (pw - cw) / 2, (ph - ch) / 2
            out = self.page.resize((W, H), Image.BICUBIC, box=(x0, y0, x0 + cw, y0 + ch)).convert("RGBA")
        else:
            out = base.convert("RGBA")
        for k, l0 in enumerate(self.lands):
            q = t
            if a.steps > 0:   # stop motion: hold each position for 1/steps s, counted from the landing
                q = l0 + math.floor((t - l0) * a.steps + 1e-6) / a.steps
            tau = q - l0
            if tau < 0:
                continue
            im, st = self.logo_layer(k, tau, zoom)
            cx, cy = self.centres[k]
            cx, cy = W / 2 + (cx - W / 2) * zoom, H / 2 + (cy - H / 2) * zoom + st["y"] * self.s * zoom
            out.alpha_composite(im, (round(cx - im.width / 2), round(cy - im.height / 2)))
        return out


# ---------- main ----------

def command_line():
    """The command, with folders left off (so a shared settings file shows no private paths)."""
    args = ["python3", "imagepop.py"] + [os.path.basename(c) if os.path.isabs(c) else c for c in sys.argv[1:]]
    return " ".join(shlex.quote(c) for c in args)


def main():
    p = argparse.ArgumentParser(description="Images pop into a row, each on its word.")
    p.add_argument("input"); p.add_argument("output")
    p.add_argument("--image", "--logo", dest="images", action="append", default=[], help="FILE@word (1 to 5, left to right)")
    p.add_argument("--bg", default="page"); p.add_argument("--y", type=float)
    p.add_argument("--size", type=float, default=0.315); p.add_argument("--gap", type=float, default=0.32)
    p.add_argument("--margin", type=float); p.add_argument("--tilt", type=float, default=5.0)
    p.add_argument("--shadow", type=float, default=0.28); p.add_argument("--push", type=float, default=0.04)
    p.add_argument("--steps", type=float, default=0); p.add_argument("--corner", type=float, default=0.22)
    p.add_argument("--from", dest="t_from"); p.add_argument("--to", dest="t_to")
    p.add_argument("--shape", default="tall", choices=["tall", "wide"])
    p.add_argument("--allow-download", action="store_true"); p.add_argument("--hint"); p.add_argument("--language")
    p.add_argument("--words"); p.add_argument("--still", type=float); p.add_argument("--rough", action="store_true")
    p.add_argument("--start", type=float, default=0); p.add_argument("--length", type=float)
    a = p.parse_args()
    if not 1 <= len(a.images) <= 5:
        raise SystemExit("Give 1 to 5 images, each as --image FILE@word (left to right).")
    safe_output(a.output)
    free = shutil.disk_usage(os.path.dirname(os.path.abspath(a.output))).free / 2 ** 30
    if free < 2:
        raise SystemExit(f"Only {free:.1f} GB free on this disk. Free some space first (2 GB or more).")
    tmp = temp_dir("imagepop_")
    try:
        run(a, tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def run(a, tmp):
    info = probe(a.input)
    audio_only = is_audio(a.input, info)
    if audio_only:
        src, fps = a.input, 30.0
        tall = a.shape == "tall"
        iw, ih = (1080, 1920) if tall else (1920, 1080)
    else:
        src = prepare_video(a.input, tmp)        # iPhone HDR -> normal colour; the original is never changed
        info = probe(src)
        iw, ih = display_size(info)
        tall = ih > iw
        fps = frame_rate(src)
    full_w = 1080 if tall else 1920
    W = even(full_w / 2 if a.rough else min(full_w, iw))
    H = even(W * ih / iw)
    on_video = a.bg == "video"
    if on_video and audio_only:
        raise SystemExit("--bg video needs a video. For a voiceover, use the page (default), a colour or a paper picture.")
    if a.y is None:
        a.y = (0.64 if tall else 0.62) if on_video else (0.45 if tall else 0.435)
    if a.margin is None:
        a.margin = 0.12 if tall else 0.08
    if on_video:
        a.push = 0.0

    logos = [parse_logo(s) for s in a.images]
    span_start = a.start
    span_len = a.length or max(0.1, duration(info) - a.start)
    need_words = any(l["target"] for l in logos) or any(x and not re.fullmatch(r"[\d.]+", x) for x in (a.t_from, a.t_to))
    words = []
    if has_audio(info):
        wav = os.path.join(tmp, "a.wav")
        extract_wav(src, span_start, span_len, wav)
        if a.words:
            words = load_words(a.words, span_start, span_start + span_len)
        else:   # always: the phrase and sentence edges come from the words too
            words, lang = transcribe(wav, span_start, a.allow_download, a.language, a.hint)
            with open(a.output + ".words.json", "w", encoding="utf-8") as f:
                json.dump({"span": [round(span_start, 3), round(span_start + span_len, 3)], "language": lang,
                           "hint": a.hint, "words": words}, f, indent=1, ensure_ascii=False)
        rms = loudness(wav)
        print("Words heard: " + " ".join(w["word"] for w in words))
    elif need_words:
        raise SystemExit("This file has no sound, so there are no words to land on. Give times instead: --image pic.png@4.3")

    # each image's word, in order, snapped to the start of its sound
    after, idxs = 0, []
    for l in logos:
        if l["time"] is not None:
            l["land"], l["word"] = l["time"], f"{l['time']:.2f} s"
            later = [i for i, w in enumerate(words) if w["start"] >= l["time"] - 0.05]
            idxs.append(later[0] if later else None)
            continue
        i = find_word(words, l["target"], l["nth"], after)
        if i is None:
            raise SystemExit(f'"{l["target"]}" (for {os.path.basename(l["path"])}) isn\'t in the words heard after the '
                             'previous image. Check the list above: fix the spelling in the .words.json and rerun with '
                             '--words, rerun with --hint "the right words", or give a time (pic.png@4.3).')
        prev_end = words[i - 1]["end"] if i > 0 else span_start
        l["land"] = onset(rms, words[i]["start"], words[i]["end"], prev_end, span_start)
        l["word"] = words[i]["word"]
        idxs.append(i)
        after = i + 1
    for k in range(1, len(logos)):
        if logos[k]["land"] < logos[k - 1]["land"] + 0.15:
            raise SystemExit("Two images land at almost the same moment. Give each its own word, left to right.")

    # when the page comes in and goes out: in the breath before the phrase, out at the end of the sentence
    first, last = logos[0]["land"], logos[-1]["land"]
    if idxs[0] is not None and words:
        j = phrase_start(words, idxs[0])
        lo = words[j - 1]["end"] if j > 0 else span_start
        t_in = max(lo, words[j]["start"] - 0.1)
        if first - t_in > 1.5:              # a long phrase: come in just before the word instead
            t_in = max(span_start, first - 0.3)
    else:
        t_in = max(span_start, first - 0.3)
    if idxs[-1] is not None and words:
        e = sentence_end(words, idxs[-1])
        nxt = words[e + 1]["start"] if e + 1 < len(words) else span_start + span_len
        t_out = min(words[e]["end"] + (0.35 if not audio_only else 0.6), nxt - 0.05)
    else:
        t_out = last + 2.0
    t_in = at_time(a.t_from, words, t_in)
    t_out = at_time(a.t_to, words, t_out)
    t_out = max(t_out, last + 0.6)
    t_in = round(max(span_start, t_in) * fps) / fps
    t_out = round(min(span_start + span_len, t_out) * fps) / fps
    if t_in > first + 1e-3:
        raise SystemExit("--from is after the first image's word. Start the page before it.")
    if on_video:
        t_in, t_out = first, t_out

    page = None if on_video else page_image(W, H, a.bg, a.push)
    painter = Painter(logos, W, H, a, page)
    plan = "  ".join(f"{os.path.basename(l['path'])} on \"{l['word']}\" at {l['land']:.2f}s" for l in logos)
    print(f"Plan: page {t_in:.2f}-{t_out:.2f}s. {plan}")

    settings = (f"{W}x{H}, {len(logos)} images, bg {a.bg}, y {a.y}, size {a.size}, gap {a.gap}, margin {a.margin}, "
                f"tilt {a.tilt}, shadow {a.shadow}, push {a.push}, steps {a.steps}\nmoment {t_in:.3f}-{t_out:.3f} s\n{plan}\n")

    if a.still is not None:
        t = a.still
        base = None
        if on_video or not (t_in <= t < t_out):
            if audio_only:
                base = page.resize((W, H)).convert("RGBA") if page else None
            else:
                fr = os.path.join(tmp, "still.png")
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.3f}", "-i", src, "-frames:v", "1",
                                "-vf", f"scale={W}:{H},setsar=1", fr], check=True)
                base = Image.open(fr).convert("RGB")
        if t_in <= t < t_out or on_video:
            img = painter.frame(t, t - t_in, base)
        else:
            img = base
        img.convert("RGB").save(a.output)
        with open(a.output + ".settings.txt", "w", encoding="utf-8") as f:
            f.write(settings + command_line() + "\n")
        print(f"Done: {a.output}")
        return

    crf, preset = ("26", "veryfast") if a.rough else ("17", "medium")
    to_yuv_a = RGB_TO_YUV.replace("yuv420p", "yuva420p")
    n_frames = max(1, int(round((t_out - t_in) * fps)))
    rate = f"{fps:g}"
    if audio_only:
        # the moment on its own, with the voice from that moment
        cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
               "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}", "-r", rate, "-i", "-",
               "-ss", f"{t_in:.3f}", "-t", f"{t_out - t_in:.3f}", "-i", src,
               "-vf", RGB_TO_YUV, "-map", "0:v", "-map", f"1:{AUDIO_MAP}", "-c:a", "aac", "-b:a", "192k",
               "-c:v", "libx264", "-crf", crf, "-preset", preset, *COLOR_TAGS, "-threads", "2",
               "-movflags", "+faststart", "-shortest", a.output]
        bases = None
    else:
        # the video as it was, with the moment laid over it from t_in to t_out (to the frame)
        off = t_in - span_start
        fc = (f"[0:v:0]scale={W}:{H},setsar=1[v];[1:v]setpts=PTS-STARTPTS+{off:.4f}/TB,{to_yuv_a}[o];"
              f"[v][o]overlay=eof_action=pass:format=auto,format=yuv420p[out]")
        cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-ss", f"{span_start:.3f}", "-t", f"{span_len:.3f}",
               "-i", src, "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}", "-r", rate, "-i", "-",
               "-filter_complex", fc, "-map", "[out]", "-map", f"0:{AUDIO_MAP}", "-c:a", "aac", "-b:a", "192k",
               "-r", rate, "-c:v", "libx264", "-crf", crf, "-preset", preset, *COLOR_TAGS, "-threads", "2",
               "-movflags", "+faststart", a.output]
        bases = None
        if on_video:   # logos over the video: read those frames so the shadow sits on the picture
            bases = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{t_in:.3f}", "-i", src, "-frames:v", str(n_frames),
                                      "-vf", f"scale={W}:{H},setsar=1,fps={rate}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                                     stdout=subprocess.PIPE)
    enc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    try:
        for j in range(n_frames):
            t = t_in + j / fps
            base = None
            if bases is not None:
                buf = bases.stdout.read(W * H * 3)
                if len(buf) < W * H * 3:
                    break
                base = Image.frombytes("RGB", (W, H), buf)
            img = painter.frame(t, t - t_in, base)
            enc.stdin.write(img.tobytes())
        enc.stdin.close()
    except BrokenPipeError:
        pass
    if enc.wait() != 0:
        raise SystemExit("ffmpeg stopped with an error (see above).")
    if bases is not None:
        bases.kill()
    with open(a.output + ".settings.txt", "w", encoding="utf-8") as f:
        f.write(settings + command_line() + "\n")
    print(f"Done: {a.output} ({W}x{H}, {fps:g} fps)")


if __name__ == "__main__":
    main()

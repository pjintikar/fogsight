"""FogSight core: dark channel prior dehazing + road-band fog score. numpy + Pillow only."""
import numpy as np
from PIL import Image


def _min_filter(x, size):
    r = size // 2
    for axis in (0, 1):
        pad = [(0, 0)] * x.ndim
        pad[axis] = (r, r)
        p = np.pad(x, pad, constant_values=np.inf)
        n = x.shape[axis]
        out = None
        for i in range(size):
            sl = [slice(None)] * x.ndim
            sl[axis] = slice(i, i + n)
            out = p[tuple(sl)] if out is None else np.minimum(out, p[tuple(sl)])
        x = out
    return x


def _box(x, k=61):
    r = k // 2
    p = np.pad(x, r, mode="reflect")
    c = np.cumsum(np.cumsum(p, 0), 1)
    c = np.pad(c, ((1, 0), (1, 0)))
    h, w = x.shape
    s = c[k:k + h, k:k + w] - c[:h, k:k + w] - c[k:k + h, :w] + c[:h, :w]
    return s / (k * k)


def dark_channel(img, size=15):
    """Darkest value across RGB in each local patch. Near 0 when clear, high in fog."""
    return _min_filter(img.min(axis=2), size)


def analyze(pil_img):
    im = pil_img.convert("RGB")
    im.thumbnail((640, 640))
    img = np.asarray(im, np.float32) / 255

    dark = dark_channel(img)
    n = max(1, dark.size // 1000)
    idx = np.argpartition(dark.ravel(), -n)[-n:]
    A = np.maximum(img.reshape(-1, 3)[idx].mean(axis=0), 0.1)  # atmospheric light

    t = 1 - 0.95 * dark_channel(img / A)  # transmission
    gray = img @ np.array([0.299, 0.587, 0.114], np.float32)
    eps = 1e-3
    mg, mt = _box(gray), _box(t)
    a = (_box(gray * t) - mg * mt) / (_box(gray * gray) - mg * mg + eps)
    t = np.clip(_box(a) * gray + _box(mt - a * mg), 0.4, 1)  # guided filter

    clear = np.clip((img - A) / t[..., None] + A, 0, 1)
    night = float(gray.mean()) < 0.25
    # Dehazing darkens the image. If it lost most of its brightness, lift it back
    # towards the original exposure so night and dim scenes stay readable.
    if clear.mean() < 0.5 * img.mean():
        target = 0.6 * float(img.mean())
        g = np.log(target) / np.log(max(float(clear.mean()), 0.02))
        clear = clear ** min(g, 1.0)

    road = dark[int(len(dark) * 0.40):int(len(dark) * 0.75)]  # score the road band, not the sky
    score = round(float(np.clip(road.mean() / 0.75, 0, 1) * 100))
    if night:
        score = min(100, score + 15)  # streetlight glare hides fog density at night
    level = "Low" if score < 35 else "Moderate" if score < 65 else "Dense"
    advice = {"Low": "Looks okay to leave. Drive normally.",
              "Moderate": "Leave with care. Low beams on, add extra time.",
              "Dense": "Wait if you can. Visibility looks poor."}[level]
    return {"night": night, "score": score, "level": level, "advice": advice,
            "dehazed": Image.fromarray((clear * 255).astype(np.uint8))}

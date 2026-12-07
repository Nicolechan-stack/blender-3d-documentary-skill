"""
post.py — Unified Cinema Finish for 1911 Mona Lisa 3D Documentary.
Identical settings across all chapters:
  - Preserves vivid Museum Crimson accent while keeping shadows cool & highlights faintly warm
  - Subtle vignette, shadow film grain, mild edge chromatic aberration
"""

import os
import numpy as np
from PIL import Image, ImageFilter

POST_SETTINGS = {
    "split_shadow_rgb": (0.94, 0.97, 1.04),    # Cool slate shadows
    "split_highlight_rgb": (1.03, 1.01, 0.97), # Faintly warm archival highlights
    "contrast": 1.07,
    "vignette_strength": 0.42,
    "grain_strength": 0.022,
    "chroma_shift_px": 1,
}


def grade_image(in_path, out_path, seed=1911):
    im = Image.open(in_path).convert("RGB")
    arr = np.asarray(im, dtype=np.float32) / 255.0
    h, w, _ = arr.shape

    # Mild edge lens fringing (1px R/B radial shift at edges)
    shift = POST_SETTINGS["chroma_shift_px"]
    if shift > 0:
        r_ch = np.roll(arr[:, :, 0], shift, axis=1)
        b_ch = np.roll(arr[:, :, 2], -shift, axis=1)
        yy, xx = np.mgrid[0:h, 0:w]
        edge_mask = np.clip(((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2, 0.0, 1.0)
        arr[:, :, 0] = arr[:, :, 0] * (1 - 0.55 * edge_mask) + r_ch * (0.55 * edge_mask)
        arr[:, :, 2] = arr[:, :, 2] * (1 - 0.55 * edge_mask) + b_ch * (0.55 * edge_mask)

    # Split tone (cool shadows, faintly warm highlights) while protecting saturated crimson
    luma = 0.2126 * arr[:, :, 0] + 0.7152 * arr[:, :, 1] + 0.0722 * arr[:, :, 2]
    maxc = np.max(arr, axis=2)
    minc = np.min(arr, axis=2)
    sat = (maxc - minc) / (maxc + 1e-5)
    neutral_w = np.clip(1.0 - sat * 2.2, 0.0, 1.0)[:, :, None]

    sh = np.array(POST_SETTINGS["split_shadow_rgb"], dtype=np.float32)[None, None, :]
    hi = np.array(POST_SETTINGS["split_highlight_rgb"], dtype=np.float32)[None, None, :]
    t = np.clip(luma, 0.0, 1.0)[:, :, None]
    tint = sh * (1.0 - t) + hi * t
    arr = arr * (1.0 - neutral_w) + (arr * tint) * neutral_w

    # Gentle S-curve contrast
    c = POST_SETTINGS["contrast"]
    arr = np.clip((arr - 0.5) * c + 0.5, 0.0, 1.0)

    # Soft cinema vignette
    yy, xx = np.mgrid[0:h, 0:w]
    dist2 = ((xx - w / 2) / (w * 0.55)) ** 2 + ((yy - h / 2) / (h * 0.62)) ** 2
    vig = 1.0 - POST_SETTINGS["vignette_strength"] * np.clip(dist2, 0.0, 1.35)
    arr *= np.clip(vig, 0.35, 1.0)[:, :, None]

    # Film grain concentrated in shadows/midtones
    rng = np.random.default_rng(seed)
    grain = rng.normal(0.0, POST_SETTINGS["grain_strength"], (h, w, 1)).astype(np.float32)
    shadow_weight = (1.0 - np.clip(luma, 0.0, 1.0) * 0.65)[:, :, None]
    arr = np.clip(arr + grain * shadow_weight, 0.0, 1.0)

    out_im = Image.fromarray((arr * 255.0).astype(np.uint8), mode="RGB")
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    out_im.save(out_path, quality=95)
    return out_path


if __name__ == "__main__":
    import sys
    if len(sys.argv) >= 3:
        grade_image(sys.argv[1], sys.argv[2])

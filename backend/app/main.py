from __future__ import annotations

import base64
import colorsys
import io
import math
import uuid
from dataclasses import dataclass
from typing import Any

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageOps

app = FastAPI(title="PickMyColor API", version="0.3.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

ANALYSIS_STORE: dict[str, dict[str, Any]] = {}


@dataclass(frozen=True)
class ColorOption:
    name: str
    hex: str


APPAREL_COLORS = [
    ColorOption("Navy", "#1F3A5F"),
    ColorOption("Royal Blue", "#2D5BFF"),
    ColorOption("Teal", "#1F8A8A"),
    ColorOption("Forest", "#2E6B3B"),
    ColorOption("Olive", "#6B7A2B"),
    ColorOption("Burgundy", "#6D1A36"),
    ColorOption("Coral", "#E76F51"),
    ColorOption("Mustard", "#C99700"),
    ColorOption("Lavender", "#8B7AA8"),
    ColorOption("Charcoal", "#3C3F46"),
]

BACKGROUND_COLORS = [
    ColorOption("Soft White", "#F4F2ED"),
    ColorOption("Warm Gray", "#D9D3C7"),
    ColorOption("Slate", "#7B8794"),
    ColorOption("Dusty Blue", "#9EB3C2"),
    ColorOption("Sand", "#D7C2A3"),
    ColorOption("Sage", "#B9C4A1"),
    ColorOption("Terracotta", "#C17B5D"),
    ColorOption("Blush", "#E7C5C0"),
    ColorOption("Deep Navy", "#25334A"),
    ColorOption("Cocoa", "#6A4E42"),
]


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/analyze")
async def analyze(image: UploadFile = File(...)) -> dict[str, Any]:
    raw_bytes = await image.read()
    img = decode_image(raw_bytes)
    if img is None:
        raise HTTPException(status_code=400, detail="Unsupported or invalid image.")

    img = resize_preserving_aspect(img, max_side=900)
    masks = build_masks(img)
    skin_undertone = infer_undertone(img, masks["skin"])

    apparel_previews: list[dict[str, str]] = []
    for color in APPAREL_COLORS:
        recolored = apply_color(img, masks["apparel"], color.hex)
        apparel_previews.append({"name": color.name, "hex": color.hex, "preview": image_to_base64(recolored)})

    background_previews: list[dict[str, str]] = []
    for color in BACKGROUND_COLORS:
        recolored = apply_color(img, masks["background"], color.hex)
        background_previews.append({"name": color.name, "hex": color.hex, "preview": image_to_base64(recolored)})

    ranked_variants = rank_variants(img, masks, skin_undertone)

    analysis_id = uuid.uuid4().hex
    ANALYSIS_STORE[analysis_id] = {
        "analysis_id": analysis_id,
        "filename": image.filename,
        "skin_undertone": skin_undertone,
        "masks": {
            "skin": mask_to_overlay_base64(img, masks["skin"]),
            "apparel": mask_to_overlay_base64(img, masks["apparel"]),
            # Backward-compatible alias for older UI.
            "shirt": mask_to_overlay_base64(img, masks["apparel"]),
            "background": mask_to_overlay_base64(img, masks["background"]),
        },
        "apparel_previews": apparel_previews,
        # Backward-compatible alias for older UI.
        "shirt_previews": apparel_previews,
        "background_previews": background_previews,
        "recommendations": {
            "top": ranked_variants[:5],
            "avoid": ranked_variants[-5:][::-1],
        },
    }

    return {
        "analysis_id": analysis_id,
        "filename": image.filename,
        "skin_undertone": skin_undertone,
        "masks": ANALYSIS_STORE[analysis_id]["masks"],
        "apparel_previews": apparel_previews,
        # Backward-compatible alias for older UI.
        "shirt_previews": apparel_previews,
        "background_previews": background_previews,
        "candidate_count": len(ranked_variants),
        "next": f"Call GET /recommendations/{analysis_id}",
    }


@app.get("/recommendations/{analysis_id}")
def recommendations(analysis_id: str) -> dict[str, Any]:
    payload = ANALYSIS_STORE.get(analysis_id)
    if payload is None:
        raise HTTPException(status_code=404, detail="analysis_id not found")
    return {
        "analysis_id": analysis_id,
        "filename": payload["filename"],
        "skin_undertone": payload["skin_undertone"],
        "recommendations": payload["recommendations"],
    }


def decode_image(raw_bytes: bytes) -> Image.Image | None:
    try:
        return Image.open(io.BytesIO(raw_bytes)).convert("RGB")
    except Exception:
        return None


def resize_preserving_aspect(img: Image.Image, max_side: int = 900) -> Image.Image:
    width, height = img.size
    current_max = max(width, height)
    if current_max <= max_side:
        return img
    scale = max_side / current_max
    return img.resize((int(width * scale), int(height * scale)), Image.Resampling.LANCZOS)


def hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    value = hex_color.lstrip("#")
    return int(value[0:2], 16), int(value[2:4], 16), int(value[4:6], 16)


def image_to_base64(img: Image.Image) -> str:
    buffer = io.BytesIO()
    img.save(buffer, format="JPEG", quality=90)
    return "data:image/jpeg;base64," + base64.b64encode(buffer.getvalue()).decode("utf-8")


def mask_to_overlay_base64(img: Image.Image, mask: Image.Image) -> str:
    red = Image.new("RGB", img.size, (255, 40, 40))
    tint = Image.blend(img, red, 0.35)
    overlaid = Image.composite(tint, img, mask)
    return image_to_base64(overlaid)


def build_masks(img: Image.Image) -> dict[str, Image.Image]:
    width, height = img.size

    person_mask = Image.new("L", (width, height), 0)
    draw_person = ImageDraw.Draw(person_mask)
    cx, cy = width // 2, int(height * 0.55)
    rx, ry = int(width * 0.28), int(height * 0.44)
    draw_person.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), fill=255)

    skin_mask = detect_skin(img)
    skin_mask = ImageChops.multiply(skin_mask, person_mask)

    apparel_mask = Image.new("L", (width, height), 0)
    draw_apparel = ImageDraw.Draw(apparel_mask)
    sx, sy = width // 2, int(height * 0.70)
    srx, sry = int(width * 0.30), int(height * 0.24)
    draw_apparel.ellipse((sx - srx, sy - sry, sx + srx, sy + sry), fill=255)
    draw_apparel.rectangle((int(width * 0.22), int(height * 0.54), int(width * 0.78), int(height * 0.92)), fill=255)
    apparel_mask = ImageChops.multiply(apparel_mask, person_mask)
    apparel_mask = ImageChops.subtract(apparel_mask, skin_mask)

    if count_mask_pixels(apparel_mask) < 400:
        fallback = Image.new("L", (width, height), 0)
        draw_fb = ImageDraw.Draw(fallback)
        draw_fb.rectangle((int(width * 0.30), int(height * 0.58), int(width * 0.70), int(height * 0.90)), fill=255)
        apparel_mask = ImageChops.multiply(fallback, person_mask)

    background_mask = ImageOps.invert(person_mask)

    return {
        "skin": skin_mask.filter(ImageFilter.GaussianBlur(1.4)),
        "apparel": apparel_mask.filter(ImageFilter.GaussianBlur(1.2)),
        "background": background_mask,
    }


def detect_skin(img: Image.Image) -> Image.Image:
    mask = Image.new("L", img.size, 0)
    in_pixels = img.load()
    out_pixels = mask.load()
    width, height = img.size

    for y in range(height):
        for x in range(width):
            r, g, b = in_pixels[x, y]
            mx = max(r, g, b)
            mn = min(r, g, b)
            if mx == 0:
                continue

            # Combination of RGB and HSV skin thresholds.
            rgb_rule = r > 95 and g > 40 and b > 20 and (mx - mn) > 15 and abs(r - g) > 15 and r > g and r > b
            h, s, v = colorsys.rgb_to_hsv(r / 255.0, g / 255.0, b / 255.0)
            hsv_rule = (0 <= h * 360 <= 50) and (0.12 <= s <= 0.68) and (v >= 0.25)

            if rgb_rule or hsv_rule:
                out_pixels[x, y] = 255

    mask = mask.filter(ImageFilter.MedianFilter(3)).filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.MinFilter(3))
    return mask


def infer_undertone(img: Image.Image, skin_mask: Image.Image) -> str:
    pixels = img.load()
    mask_pixels = skin_mask.load()
    width, height = img.size

    total = 0
    sum_r = 0
    sum_b = 0
    for y in range(height):
        for x in range(width):
            if mask_pixels[x, y] > 80:
                r, _, b = pixels[x, y]
                total += 1
                sum_r += r
                sum_b += b

    if total < 150:
        return "neutral"

    avg_r = sum_r / total
    avg_b = sum_b / total
    diff = avg_r - avg_b

    if diff > 20:
        return "warm"
    if diff < 6:
        return "cool"
    return "neutral"


def apply_color(img: Image.Image, mask: Image.Image, hex_color: str) -> Image.Image:
    target_rgb = hex_to_rgb(hex_color)
    luminance = ImageOps.grayscale(img)

    # Keep image shading by colorizing from grayscale, then blend through mask.
    colorized = ImageOps.colorize(luminance, black="#101010", white=hex_color)
    blended = Image.blend(img, colorized, 0.78)

    return Image.composite(blended, img, mask)


def rank_variants(img: Image.Image, masks: dict[str, Image.Image], undertone: str) -> list[dict[str, Any]]:
    variants: list[dict[str, Any]] = []

    for i in range(10):
        apparel = APPAREL_COLORS[i]
        bg = BACKGROUND_COLORS[i]

        variant = apply_color(img, masks["apparel"], apparel.hex)
        variant = apply_color(variant, masks["background"], bg.hex)

        contrast = contrast_score(apparel.hex, bg.hex)
        harmony = harmony_score(apparel.hex, bg.hex, undertone)
        total = 0.55 * contrast + 0.45 * harmony

        variants.append(
            {
                "variant_id": f"variant_{i + 1}",
                "apparel": {"name": apparel.name, "hex": apparel.hex},
                # Backward-compatible alias for older UI.
                "shirt": {"name": apparel.name, "hex": apparel.hex},
                "background": {"name": bg.name, "hex": bg.hex},
                "scores": {
                    "contrast": round(contrast, 3),
                    "harmony": round(harmony, 3),
                    "total": round(total, 3),
                },
                "reason": f"Worn-color/background contrast {contrast:.2f}; harmony {harmony:.2f} with {undertone} undertone",
                "preview": image_to_base64(variant),
            }
        )

    return sorted(variants, key=lambda x: x["scores"]["total"], reverse=True)


def contrast_score(hex1: str, hex2: str) -> float:
    c1 = tuple(v / 255.0 for v in hex_to_rgb(hex1))
    c2 = tuple(v / 255.0 for v in hex_to_rgb(hex2))
    l1 = relative_luminance(c1)
    l2 = relative_luminance(c2)
    ratio = (max(l1, l2) + 0.05) / (min(l1, l2) + 0.05)
    return clamp((ratio - 1.0) / 8.0, 0.0, 1.0)


def relative_luminance(rgb: tuple[float, float, float]) -> float:
    def linearize(c: float) -> float:
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    r, g, b = linearize(rgb[0]), linearize(rgb[1]), linearize(rgb[2])
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def harmony_score(shirt_hex: str, bg_hex: str, undertone: str) -> float:
    shirt_h = hue_from_hex(shirt_hex)
    bg_h = hue_from_hex(bg_hex)
    diff = min(abs(shirt_h - bg_h), 360.0 - abs(shirt_h - bg_h))

    hue_component = 1.0 - min(abs(diff - 90.0) / 90.0, 1.0)

    warm_ranges = ((0, 70), (330, 360))
    cool_ranges = ((160, 270),)

    undertone_bonus = 0.5
    if undertone == "warm":
        undertone_bonus = 0.8 if in_hue_ranges(shirt_h, warm_ranges) else 0.35
    elif undertone == "cool":
        undertone_bonus = 0.8 if in_hue_ranges(shirt_h, cool_ranges) else 0.35

    return clamp(0.65 * hue_component + 0.35 * undertone_bonus, 0.0, 1.0)


def in_hue_ranges(hue: float, ranges: tuple[tuple[int, int], ...]) -> bool:
    return any(low <= hue <= high for low, high in ranges)


def hue_from_hex(hex_color: str) -> float:
    r, g, b = hex_to_rgb(hex_color)
    h, _, _ = colorsys.rgb_to_hsv(r / 255.0, g / 255.0, b / 255.0)
    return h * 360.0


def count_mask_pixels(mask: Image.Image) -> int:
    return sum(1 for p in mask.getdata() if p > 0)


def clamp(value: float, min_v: float, max_v: float) -> float:
    return max(min_v, min(max_v, value))

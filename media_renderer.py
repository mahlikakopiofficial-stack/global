"""Create original, silent vertical MP4 videos for MAHLIKA social drafts.

Requires Pillow and imageio-ffmpeg. No stock clips, third-party audio, or copyrighted
music are used. Output is a local draft; this module never uploads or publishes.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
from urllib.parse import urlparse

DISCLAIMER = "For information and education only; not investment advice."
WIDTH = 1080
HEIGHT = 1920
FPS = 24
SECONDS_PER_SLIDE = 4


def _host(url: str) -> str:
    try:
        return (urlparse(url).hostname or "").lower()
    except ValueError:
        return ""


def build_video_slides(package: dict) -> list[dict]:
    """Convert a queued package into a small set of clearly attributed vertical slides."""
    content_type = str(package.get("content_type") or "")
    title = str(package.get("title") or "MAHLIKA Market Update")
    caption = str(package.get("caption") or "")
    sources = package.get("source_urls", [])
    if isinstance(sources, str):
        try:
            sources = json.loads(sources)
        except (TypeError, ValueError):
            sources = []
    if not isinstance(sources, list):
        sources = []
    source_hosts = sorted({_host(str(value)) for value in sources if _host(str(value))})
    source_lines = source_hosts[:4] or ["Source details in caption"]

    lines = [line.strip() for line in caption.splitlines() if line.strip()]
    crypto_lines = [line for line in lines if "/USDT:" in line]
    forex_lines = [line for line in lines if line.startswith("USD/") and "reference date:" in line]
    slides = [
        {"heading": "MAHLIKA", "eyebrow": "UNDERSTAND THE WORLD. FOLLOW THE MARKETS.",
         "lines": ["CRYPTO & FOREX", "MARKET BRIEF", "Data-led. Sourced. Educational."]},
    ]
    if content_type == "market_brief":
        if crypto_lines:
            slides.append({"heading": "CRYPTO SPOT", "eyebrow": "24-HOUR EXCHANGE SNAPSHOT",
                           "lines": crypto_lines[:6]})
        if forex_lines:
            slides.append({"heading": "FOREX REFERENCES", "eyebrow": "DATED REFERENCE RATES — NOT LIVE DEALER QUOTES",
                           "lines": forex_lines[:6]})
        if not crypto_lines and not forex_lines:
            slides.append({"heading": "MARKET UPDATE", "eyebrow": "DATA SNAPSHOT",
                           "lines": [line[:110] for line in lines[1:6]]})
    else:
        publisher_line = next((line for line in lines if line.startswith("Publisher:")), "")
        headline = next((line for line in lines if line == title), title)
        slides.append({"heading": "MAJOR NEWS", "eyebrow": publisher_line or "OFFICIAL-SOURCE HEADLINE",
                       "lines": [headline]})
        slides.append({"heading": "EDITORIAL NOTE", "eyebrow": "READ THE ORIGINAL RELEASE",
                       "lines": ["This is a headline alert, not a full verification of the report.",
                                 "Check the publisher's original release and any later updates."]})
    slides.append({
        "heading": "SOURCES & NOTES",
        "eyebrow": "MARKET DATA IS A SNAPSHOT, NOT A SIGNAL",
        "lines": source_lines + [DISCLAIMER],
    })
    return slides


def _font(ImageFont, size: int, bold: bool = False):
    windows_name = "arialbd.ttf" if bold else "arial.ttf"
    windows_font = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts" / windows_name
    candidates = (
        [str(windows_font), "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]
        if bold else
        [str(windows_font), "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]
    )
    for candidate in candidates:
        try:
            return ImageFont.truetype(candidate, size=size)
        except OSError:
            continue
    return ImageFont.load_default()


def _wrap(draw, text: str, font, max_width: int) -> list[str]:
    words = str(text).split()
    if not words:
        return [""]
    result = []
    current = words[0]
    for word in words[1:]:
        proposal = current + " " + word
        if draw.textlength(proposal, font=font) <= max_width:
            current = proposal
        else:
            result.append(current)
            current = word
    result.append(current)
    return result


def _make_frame(slide: dict, index: int, total: int, generated: str):
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError as exc:
        raise RuntimeError("Video renderer dependencies are missing. Run SETUP_MAHLIKA.bat again.") from exc

    image = Image.new("RGB", (WIDTH, HEIGHT), (10, 12, 16))
    draw = ImageDraw.Draw(image)
    # Original understated geometric design in MAHLIKA black and gold.
    draw.rectangle((0, 0, WIDTH, 20), fill=(205, 171, 95))
    draw.rectangle((72, 178, 1008, 181), fill=(72, 63, 44))
    draw.rectangle((72, 1620, 1008, 1623), fill=(72, 63, 44))
    brand_font = _font(ImageFont, 46, True)
    eyebrow_font = _font(ImageFont, 25, True)
    heading_font = _font(ImageFont, 72, True)
    body_font = _font(ImageFont, 43, False)
    footer_font = _font(ImageFont, 23, False)
    gold = (218, 187, 119)
    white = (245, 245, 241)
    muted = (158, 166, 176)

    draw.text((82, 86), "MAHLIKA", font=brand_font, fill=gold)
    draw.text((82, 245), str(slide.get("eyebrow", ""))[:120].upper(),
              font=eyebrow_font, fill=muted)
    heading = str(slide.get("heading", "MARKET UPDATE"))
    y = 335
    for line in _wrap(draw, heading, heading_font, 900):
        draw.text((82, y), line, font=heading_font, fill=white)
        y += 92

    y += 48
    for raw_line in slide.get("lines", [])[:8]:
        font = body_font
        wrapped = _wrap(draw, str(raw_line), font, 900)
        for line in wrapped[:3]:
            if y > 1450:
                break
            draw.rounded_rectangle((82, y + 9, 94, y + 51), radius=4, fill=gold)
            draw.text((120, y), line, font=font, fill=white)
            y += 67
        y += 24
    footer = f"{generated}   •   {index + 1}/{total}"
    draw.text((82, 1664), footer[:100], font=footer_font, fill=muted)
    draw.text((82, 1732), "FOR INFORMATION & EDUCATION ONLY", font=footer_font, fill=gold)
    draw.text((82, 1775), "NOT INVESTMENT ADVICE", font=footer_font, fill=muted)
    return image


def render_video(package: dict, output_path: str | os.PathLike,
                 seconds_per_slide: int = SECONDS_PER_SLIDE) -> dict:
    """Render a silent 1080x1920 H.264 MP4 with original graphics and no audio."""
    try:
        import imageio_ffmpeg
    except ImportError as exc:
        raise RuntimeError("Video encoder is missing. Run SETUP_MAHLIKA.bat again.") from exc
    if not isinstance(seconds_per_slide, int) or not 2 <= seconds_per_slide <= 10:
        raise ValueError("seconds_per_slide must be between 2 and 10.")
    slides = build_video_slides(package)
    generated = str(package.get("observed_at") or package.get("created_at") or "Market snapshot")
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    writer = imageio_ffmpeg.write_frames(
        str(path), (WIDTH, HEIGHT), fps=FPS, codec="libx264",
        pix_fmt_in="rgb24", pix_fmt_out="yuv420p", macro_block_size=16,
        ffmpeg_log_level="error",
    )
    writer.send(None)
    try:
        for index, slide in enumerate(slides):
            frame = _make_frame(slide, index, len(slides), generated)
            raw = frame.tobytes()
            for _ in range(FPS * seconds_per_slide):
                writer.send(raw)
    except Exception:
        writer.close()
        try:
            path.unlink(missing_ok=True)
        except OSError:
            pass
        raise
    writer.close()
    if not path.exists() or path.stat().st_size <= 1024:
        raise RuntimeError("Video encoder did not create a valid MP4 file.")
    return {
        "path": str(path.resolve()),
        "width": WIDTH,
        "height": HEIGHT,
        "fps": FPS,
        "duration_seconds": len(slides) * seconds_per_slide,
        "has_audio": False,
        "slides": len(slides),
    }

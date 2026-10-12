#!/usr/bin/env python3
"""Write docs/guide.pdf from the same card tutorials the Help panel shows."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from backend.gallery import CARDS  # noqa: E402
from fpdf import FPDF


def font_path() -> Path | None:
    try:
        found = subprocess.check_output(
            ["fc-match", "-f", "%{file}", "DejaVu Sans"],
            text=True,
        ).strip()
        if found and Path(found).exists():
            return Path(found)
    except (OSError, subprocess.CalledProcessError):
        pass
    for candidate in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        "/System/Library/Fonts/Supplemental/Arial.ttf",
    ):
        if Path(candidate).exists():
            return Path(candidate)
    return None


def main() -> None:
    out = ROOT / "docs" / "guide.pdf"
    out.parent.mkdir(parents=True, exist_ok=True)
    pdf = FPDF(format="A4")
    pdf.set_auto_page_break(auto=True, margin=18)
    chosen = font_path()
    if chosen:
        pdf.add_font("Body", "", str(chosen))
        family = "Body"
    else:
        family = "Helvetica"
    pdf.add_page()
    pdf.set_fill_color(12, 14, 11)
    pdf.rect(0, 0, 210, 36, "F")
    pdf.set_text_color(198, 255, 74)
    pdf.set_font(family, size=18)
    pdf.set_xy(16, 12)
    pdf.cell(0, 10, "redactedMotion")
    pdf.set_text_color(20, 24, 16)
    pdf.set_xy(16, 46)
    pdf.set_font(family, size=12)

    def body(text: str, size: int = 11, line: float = 6) -> None:
        pdf.set_x(16)
        pdf.set_font(family, size=size)
        pdf.multi_cell(178, line, text)

    body(
        "A bench for line-art motion that glitch effects can grab. "
        "It is the sister app to redactedMosh: black frames, strokes, then a file you can drop on a clip.\n\n"
        "Install once, from the project folder:\n"
        "    ./install.sh\n"
        "    motion\n\n"
        "install.sh sees macOS or Linux, installs uv and Python 3.13, ffmpeg if it is missing, "
        "and the Python packages including ManimGX. Then it builds the UI. "
        "The last step tries to build ff-tracking. If that fails, the Tracker card still runs.\n\n"
        "Double-click launchers: install.sh also runs launchers/install-launchers.sh. "
        "On a Mac the Desktop gets Start redactedMotion, Start redactedMosh, Start redactedClip, "
        "Start redacted Suite, Update redacted Suite and Stop redacted Suite (right-click and Open the first time). "
        "On Zorin or Ubuntu they go on the Desktop and in the app menu; right-click one for Update and start, or Stop. "
        "A launcher stops an old copy still on the port (8741 here), rebuilds the UI if the code changed, "
        "starts the app in the background with a log in ~/Moshes/logs/motion.log, waits for it, and opens the browser. "
        "If it fails, a box shows the last lines of the log.\n\n"
        "Open the page the motion command prints. Pick a card on the left. "
        "Set the film on the right. Hit the green button. "
        "The file is written to ~/Moshes/motion and plays in the middle.\n\n"
        "Send to redactedMosh copies that file into ~/Moshes/media "
        "(or REDACTED_MOSH_MEDIA if you set it).\n\n"
        "Quick look renders a short 12 fps draft so you can see the idea before a 1080p or 4K pass. "
        "4K on a machine with no strong GPU is slow. That is expected: ManimGX falls back to the CPU.",
        size=12,
        line=7,
    )

    body("Cards", size=14, line=8)
    for card in CARDS:
        pdf.set_text_color(30, 70, 10)
        body(f"{card['index']}  {card['title']}", size=13, line=8)
        pdf.set_text_color(20, 24, 16)
        body(card["blurb"] + " " + card["tutorial"])
        pdf.ln(2)

    body("Film files", size=14, line=8)
    body(
        "Frames: 16:9, 9:16, and 1:1. Sizes: draft, 720p, 1080p, and 4K.\n"
        "MP4 is H.264. ProRes 4444 is a .mov. WebM can keep a transparent background. "
        "GIF is a small preview. PNG sequence is a folder of frames plus a zip.\n\n"
        "Alpha knocks out black. Use it on WebM, ProRes, or PNG when you want the lines "
        "to sit on top of a clip in redactedMosh. MP4 and GIF stay opaque.\n\n"
        "Beat lock: drop a WAV or MP3 on the Beat card. librosa marks the hits and the bars. "
        "Set Sync to Beats or Bars, then render. Letters, the Lorenz stroke, the Fourier pen, "
        "the helicoid morph, and the lens cuts read that track.\n\n"
        "Describe it: with no key, your sentence picks the closest card. "
        "With OPENAI_API_KEY or ANTHROPIC_API_KEY (or REDACTED_LLM_API_KEY plus "
        "REDACTED_LLM_BASE_URL), a model writes a ManimGX scene. The scene may only import "
        "manimgx and numpy. If it fails, the closest card runs instead.\n\n"
        "Tracker lens: twelve looks (paper, thermal, mono, phosphor, amber, navy, neon, ice, "
        "crt, invert, sunset, difference), brackets labeled with the real pixel of the box, "
        "a red lock, a row tear, and a camera that leans toward the ink.\n\n"
        "ff-tracking (https://github.com/mrsarac/ff-tracking) is the upstream lens. "
        "It films its own glyph HUD. macOS builds it with Skia Metal. "
        "The published crate pins Metal for every non-Windows target, so Linux cannot use that "
        "binary as shipped. install.sh retries with Vulkan. If the binary is missing or will not "
        "run, the Tracker card says so and uses the OpenCV + ffmpeg lens instead. "
        "Pointing any clip — a ManimGX export or a code-screen grab — always uses that lens, "
        "because the upstream shader reads its own flat.mp4, not an arbitrary file.\n\n"
        "Logo backdrop: the animated code face behind the redactedMotion name is the suite backdrop, "
        "the same one redactedMosh and redactedClip use. The whole face shows, ears included, scaled to fit, with the name across its chin. "
        "It is an animated WebP of about 270 KB "
        "(cut down from a 9.5 MB GIF). With Reduce motion on in macOS or Linux settings, a still frame shows.\n\n"
        "Engines: ManimGX (https://github.com/academa-labs/manimgx) renders the pictures. "
        "Do not install the manim package. This app does not reimplement either engine.",
    )
    pdf.output(str(out))
    print(out)


if __name__ == "__main__":
    main()

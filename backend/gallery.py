"""Cards on the bench. The Help panel and the guide read this same list."""

from __future__ import annotations

CARDS = [
    {
        "id": "sacred",
        "kind": "scene",
        "index": "01",
        "title": "Sacred wire",
        "blurb": "Metatron, a merkaba, a tesseract, or a torus knot. Spinning strokes on black.",
        "tutorial": "Pick a figure. Set the ink and how fast it turns. Render. The background stays black and the marks are lines, so a mosh glitch has an edge to grab. Torus knot adds two whole-number sliders, p and q.",
        "action": "Render",
        "fields": [
            {
                "key": "figure",
                "label": "Figure",
                "type": "select",
                "default": "metatron",
                "options": [
                    {"value": "metatron", "label": "Metatron"},
                    {"value": "merkaba", "label": "Merkaba"},
                    {"value": "tesseract", "label": "Tesseract"},
                    {"value": "torus", "label": "Torus knot"},
                ],
            },
            {"key": "color", "label": "Ink", "type": "color", "default": "#C6FF4A"},
            {"key": "color2", "label": "Second ink", "type": "color", "default": "#F4F4F4"},
            {"key": "speed", "label": "Spin", "type": "range", "min": 0.2, "max": 2, "step": 0.1, "default": 0.8},
            {"key": "stroke", "label": "Stroke", "type": "range", "min": 1, "max": 6, "step": 0.5, "default": 2},
            {
                "key": "p",
                "label": "Knot p",
                "type": "range",
                "min": 2,
                "max": 5,
                "step": 1,
                "default": 2,
                "when": {"key": "figure", "equals": "torus"},
            },
            {
                "key": "q",
                "label": "Knot q",
                "type": "range",
                "min": 3,
                "max": 9,
                "step": 1,
                "default": 3,
                "when": {"key": "figure", "equals": "torus"},
            },
        ],
    },
    {
        "id": "lorenz",
        "kind": "scene",
        "index": "02",
        "title": "Lorenz",
        "blurb": "The butterfly, drawn as one growing stroke.",
        "tutorial": "Sigma, rho, and beta are the classic knobs. Leave them if you don't care. The line grows for the length of the clip while the camera orbits. With a beat loaded, the line jumps forward on each hit and a red lock flashes.",
        "action": "Render",
        "fields": [
            {"key": "sigma", "label": "Sigma", "type": "range", "min": 1, "max": 20, "step": 0.5, "default": 10},
            {"key": "rho", "label": "Rho", "type": "range", "min": 1, "max": 48, "step": 0.5, "default": 28},
            {"key": "beta", "label": "Beta", "type": "range", "min": 0.5, "max": 6, "step": 0.1, "default": 2.7},
            {"key": "color", "label": "Ink", "type": "color", "default": "#C6FF4A"},
            {"key": "speed", "label": "Orbit", "type": "range", "min": 0.2, "max": 2, "step": 0.1, "default": 0.8},
            {"key": "stroke", "label": "Stroke", "type": "range", "min": 1, "max": 6, "step": 0.5, "default": 2},
        ],
    },
    {
        "id": "hopf",
        "kind": "scene",
        "index": "03",
        "title": "Hopf rings",
        "blurb": "Linked circles from the Hopf fibration, one color per ring.",
        "tutorial": "More rings, a denser bundle. Two inks blend from the inner rings to the outer ones. The camera keeps moving. Quick look is the fast draft when you only want to see the bundle.",
        "action": "Render",
        "fields": [
            {"key": "rings", "label": "Rings", "type": "range", "min": 8, "max": 28, "step": 1, "default": 16},
            {"key": "color", "label": "Ink", "type": "color", "default": "#C6FF4A"},
            {"key": "color2", "label": "Second ink", "type": "color", "default": "#7EE7FF"},
            {"key": "speed", "label": "Orbit", "type": "range", "min": 0.2, "max": 2, "step": 0.1, "default": 0.7},
            {"key": "stroke", "label": "Stroke", "type": "range", "min": 1, "max": 6, "step": 0.5, "default": 2},
        ],
    },
    {
        "id": "fourier",
        "kind": "scene",
        "index": "04",
        "title": "Fourier draw",
        "blurb": "Rotating arrows that draw a word or an SVG you drop in.",
        "tutorial": "Type a word, or drop an SVG logo (outlines work, photos don't). Arrows is how many circles. The faint path is the real outline. The pen chases it. With beats on, the pen holds, then sweeps on the hit.",
        "action": "Render",
        "upload": "svg",
        "fields": [
            {"key": "text", "label": "Word", "type": "text", "default": "redacted"},
            {"key": "arrows", "label": "Arrows", "type": "range", "min": 6, "max": 32, "step": 1, "default": 20},
            {"key": "color", "label": "Ink", "type": "color", "default": "#C6FF4A"},
            {"key": "stroke", "label": "Stroke", "type": "range", "min": 1, "max": 6, "step": 0.5, "default": 2},
        ],
    },
    {
        "id": "dots",
        "kind": "scene",
        "index": "05",
        "title": "Dot cloud",
        "blurb": "A cloud of dots. Sphere, torus, helix, or a flat disk.",
        "tutorial": "Pick a shape and a count. Two colors paint the cloud from low to high. Dots read well under the tracker lens. Stroke is the size of each dot.",
        "action": "Render",
        "fields": [
            {
                "key": "shape",
                "label": "Shape",
                "type": "select",
                "default": "sphere",
                "options": [
                    {"value": "sphere", "label": "Sphere"},
                    {"value": "torus", "label": "Torus"},
                    {"value": "helix", "label": "Helix"},
                    {"value": "disk", "label": "Disk"},
                ],
            },
            {"key": "count", "label": "Dots", "type": "range", "min": 200, "max": 2400, "step": 100, "default": 900},
            {"key": "color", "label": "Low", "type": "color", "default": "#C6FF4A"},
            {"key": "color2", "label": "High", "type": "color", "default": "#FFFFFF"},
            {"key": "speed", "label": "Spin", "type": "range", "min": 0.2, "max": 2, "step": 0.1, "default": 0.8},
            {"key": "stroke", "label": "Dot size", "type": "range", "min": 1, "max": 8, "step": 0.5, "default": 2.5},
        ],
    },
    {
        "id": "helicoid",
        "kind": "scene",
        "index": "06",
        "title": "Helicoid",
        "blurb": "A helicoid bends into a catenoid. Wires only, no skin.",
        "tutorial": "The surface turns from a spiral ramp into a tube without stretching. The camera orbits the whole way. With beats on, each hit pushes the morph forward and flashes the lock.",
        "action": "Render",
        "fields": [
            {"key": "color", "label": "Ink", "type": "color", "default": "#C6FF4A"},
            {"key": "speed", "label": "Orbit", "type": "range", "min": 0.2, "max": 2, "step": 0.1, "default": 0.7},
            {"key": "stroke", "label": "Stroke", "type": "range", "min": 1, "max": 6, "step": 0.5, "default": 1.5},
        ],
    },
    {
        "id": "kinetic",
        "kind": "scene",
        "index": "07",
        "title": "Kinetic type",
        "blurb": "Letters hit on the beat, or on a steady clock if you have no track.",
        "tutorial": "Load a beat on the Beat card first if you want the letters to land on kicks. Then type a short line. Each new beat brings the next letter. After the word is in, later hits flash the red lock.",
        "action": "Render",
        "fields": [
            {"key": "text", "label": "Line", "type": "text", "default": "REDACTED"},
            {"key": "color", "label": "Ink", "type": "color", "default": "#C6FF4A"},
            {"key": "size", "label": "Size", "type": "range", "min": 48, "max": 120, "step": 2, "default": 78},
        ],
    },
    {
        "id": "describe",
        "kind": "describe",
        "index": "08",
        "title": "Describe it",
        "blurb": "Say what you want in a sentence. A key writes a scene. Otherwise the closest card is filled in.",
        "tutorial": "Try “a slow green merkaba” or “draw the word redacted”. With no API key, the box matches your words to a card and renders that. With OPENAI_API_KEY or ANTHROPIC_API_KEY, it writes a ManimGX scene, checks it, and renders it. If the written scene fails, the closest card runs instead.",
        "action": "Make this",
        "fields": [
            {
                "key": "prompt",
                "label": "Describe the picture",
                "type": "textarea",
                "default": "a slow green merkaba on black",
            }
        ],
    },
    {
        "id": "beats",
        "kind": "beats",
        "index": "09",
        "title": "Beat lock",
        "blurb": "Drop a WAV or MP3. Beats and bars get saved for the next picture.",
        "tutorial": "Drop the track and wait for the BPM. Turn Sync to Beats or Bars in the Film section, then render any picture card. Letters, the growing Lorenz line, the Fourier pen, and the lens cuts all read this track. The clip length still wins: raise Duration to keep more hits.",
        "action": "Read beats",
        "upload": "audio",
        "fields": [],
    },
    {
        "id": "lens",
        "kind": "lens",
        "index": "10",
        "title": "Tracker lens",
        "blurb": "Twelve looks, brackets with real coordinates, and a camera that leans into the ink.",
        "tutorial": "Render a picture first, or drop a video. Each cut is a new look: paper, thermal, phosphor, amber, and the rest. The badge under the title tells you which engine ran. Pointing a clip here uses the OpenCV lens, because ff-tracking's own lens is locked to its glyph film.",
        "action": "Render lens",
        "upload": "video",
        "fields": [
            {
                "key": "cut",
                "label": "Cut",
                "type": "select",
                "default": "half",
                "options": [
                    {"value": "half", "label": "Every half second"},
                    {"value": "beat", "label": "On each beat"},
                    {"value": "bar", "label": "On each bar"},
                ],
            }
        ],
    },
    {
        "id": "export",
        "kind": "export",
        "index": "11",
        "title": "Export",
        "blurb": "H.264, ProRes 4444, WebM with alpha, GIF, or a PNG sequence.",
        "tutorial": "Pick a film you already rendered. Choose the file type in Film. Alpha knocks the black out so redactedMosh can lay the line art over a clip. It applies to WebM, ProRes, and PNG. Send to redactedMosh copies the file into ~/Moshes/media.",
        "action": "Export",
        "fields": [],
    },
]


def card_by_id(card_id: str) -> dict | None:
    for card in CARDS:
        if card["id"] == card_id:
            return card
    return None


def defaults_for(card_id: str) -> dict:
    card = card_by_id(card_id) or {}
    values = {}
    for field in card.get("fields") or []:
        values[field["key"]] = field.get("default")
    return values

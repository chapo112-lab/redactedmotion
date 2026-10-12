# redactedMotion

Line-art motion for glitch work. Sister app to redactedMosh: black frames, strokes, then a file you can lay over a clip.

Pick a card, move a slider, hit the green button. No manual. One job at a time.

## Install

macOS (Apple silicon or Intel):

```bash
git clone https://github.com/chapo112-lab/redactedmotion.git ~/redactedmotion && cd ~/redactedmotion && ./install.sh
```

Linux (ZorinOS, Ubuntu, and other Debian-family systems):

```bash
git clone https://github.com/chapo112-lab/redactedmotion.git ~/redactedmotion && cd ~/redactedmotion && ./install.sh
```

Then launch it:

```bash
motion
```

If the shell says `motion` is not found, open a new terminal, or run `~/.local/bin/motion`. `motion dev` runs the Vite dev server next to the API.

`install.sh` sees macOS or Linux. It installs [uv](https://docs.astral.sh/uv/), Python 3.13, [ManimGX](https://github.com/academa-labs/manimgx), ffmpeg if it is missing, and the UI. The last step tries to build [ff-tracking](https://github.com/mrsarac/ff-tracking). If that build fails, the app still runs.

`install.sh` sees macOS or Linux. It installs [uv](https://docs.astral.sh/uv/), Python 3.13, [ManimGX](https://github.com/academa-labs/manimgx), ffmpeg if it is missing, and the UI. The last step tries to build [ff-tracking](https://github.com/mrsarac/ff-tracking). If that build fails, the app still runs.

`motion` opens the studio. `motion dev` runs the Vite dev server.

Films are written to `~/Moshes/motion`. **Send to redactedMosh** copies the current file into `~/Moshes/media` (override with `REDACTED_MOSH_MEDIA`).

Node.js 20 or newer is required for the UI.

## Cards

- **Sacred wire** — Metatron, merkaba, tesseract, torus knot
- **Lorenz** — the attractor as one growing stroke
- **Hopf rings** — linked circles
- **Fourier draw** — rotating arrows draw a word or an SVG outline
- **Dot cloud** — sphere, torus, helix, disk
- **Helicoid** — wireframe morph into a catenoid
- **Kinetic type** — letters on the beat
- **Describe it** — a sentence. With no API key, the closest card is used. With `OPENAI_API_KEY` or `ANTHROPIC_API_KEY`, a model writes a ManimGX scene
- **Beat lock** — WAV or MP3, beats and bars via librosa
- **Tracker lens** — twelve looks, brackets, a lock, a leaning camera
- **Export** — MP4 (H.264), ProRes 4444, WebM with alpha, GIF, PNG sequence. 16:9, 9:16, 1:1 at draft, 720p, 1080p, or 4K

Help in the app has a short note on each card. The same text is in `docs/guide.pdf`.

## Engines

Pictures are rendered by ManimGX (`pip install manimgx`, Python 3.13+). This app does not reimplement it. On a machine with no strong GPU, ManimGX draws on the CPU. 4K will take a while. Use **Quick look** first.

The tracker lens you point at a clip is an OpenCV + ffmpeg pass: twelve looks (paper, thermal, mono, phosphor, amber, navy, neon, ice, crt, invert, sunset, difference), boxes labeled with their real pixel, a red lock, a tear, chromatic aberration, and a camera that leans toward the ink. The card says which engine ran.

ff-tracking itself is a Skia film of its own glyph HUD (Metal on macOS, Vulkan on Windows). The published crate pins Metal for every non-Windows target, and its lens reads its own `flat.mp4`, not an arbitrary video. `install.sh` tries a Vulkan build on Linux. On the Linux VM used to build this app, Skia compiled and then the link failed: the bundled ffmpeg wants `x264_encoder_open_163` and the system libx264 exports `x264_encoder_open_164`. The Tracker card says so and uses the OpenCV lens. Pointing a clip at that card always uses the OpenCV lens, because that is the pass that can follow ink in your picture. A Mac build of the upstream binary is reported in the UI when `target/release/lens` exists.

## Describe it

No key:

```text
a slow green merkaba
```

picks the sacred-wire card and fills the sliders.

With a key, set `OPENAI_API_KEY` or `ANTHROPIC_API_KEY`. Optional: `REDACTED_LLM_API_KEY`, `REDACTED_LLM_BASE_URL`, and `REDACTED_LLM_MODEL` for any OpenAI-compatible endpoint.

## Develop

```bash
./install.sh
motion dev
```

API on port 8741, UI on port 8742. Override with `MOTION_API_PORT` and `MOTION_UI_PORT`.

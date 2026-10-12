#!/usr/bin/env bash
# Try to build mrsarac/ff-tracking.
# macOS uses the repo as published (Skia Metal).
# Linux: the published crate pins Metal for every non-Windows target, so this
# script first records that stock build, then retries with the Vulkan context
# the Windows target already uses. The shader and HUD are not rewritten.
set -u

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SHARE="${HOME}/.local/share/redacted-motion"
SRC="${SHARE}/ff-tracking"
LOG="${SHARE}/ff-tracking-build.log"
NOTE="${SHARE}/engine.json"
mkdir -p "$SHARE"

rust_ok() {
  command -v rustc >/dev/null 2>&1 || return 1
  local ver
  ver="$(rustc --version | awk '{print $2}')"
  python3 - "$ver" <<'PY'
import sys
parts = [int(p) for p in sys.argv[1].split(".")[:2]]
sys.exit(0 if parts >= [1, 85] else 1)
PY
}

if ! rust_ok; then
  if command -v rustup >/dev/null 2>&1; then
    rustup update stable
    rustup default stable
  else
    curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh -s -- -y
    # shellcheck disable=SC1090
    source "${HOME}/.cargo/env"
    rustup default stable
  fi
fi

if [[ ! -d "$SRC/.git" ]]; then
  git clone --depth 1 https://github.com/mrsarac/ff-tracking.git "$SRC"
else
  git -C "$SRC" pull --ff-only || true
fi

os="$(uname -s)"
{
  echo "=== stock build $(date -u +%Y-%m-%dT%H:%M:%SZ) on $os ==="
  if [[ "$os" == "Darwin" ]]; then
    (cd "$SRC" && cargo build --release -p lens -p flat)
    status=$?
  else
    (cd "$SRC" && cargo build --release -p lens -p flat)
    status=$?
    echo "stock exit $status"
    if [[ $status -ne 0 ]]; then
      echo "=== linux vulkan retry ==="
      WORK="${SHARE}/ff-tracking-vulkan"
      rm -rf "$WORK"
      cp -a "$SRC" "$WORK"
      python3 - "$WORK" <<'PY'
import pathlib, sys
root = pathlib.Path(sys.argv[1])
old = """#[cfg(not(windows))]
use fframes_skia_renderer::metal::SkiaMetalCtx as SkiaGpuCtx;
#[cfg(windows)]
use fframes_skia_renderer::vulkan::SkiaVulkanCtx as SkiaGpuCtx;"""
new = """#[cfg(target_os = "macos")]
use fframes_skia_renderer::metal::SkiaMetalCtx as SkiaGpuCtx;
#[cfg(not(target_os = "macos"))]
use fframes_skia_renderer::vulkan::SkiaVulkanCtx as SkiaGpuCtx;"""
for rel in ("lens/src/main.rs", "flat/src/main.rs"):
    path = root / rel
    text = path.read_text()
    if old not in text:
        raise SystemExit(f"metal import not found in {rel}")
    path.write_text(text.replace(old, new, 1))
for rel in ("lens/Cargo.toml", "flat/Cargo.toml"):
    path = root / rel
    path.write_text(path.read_text().replace('features = ["metal"]', 'features = ["vulkan"]'))
print("patched for vulkan")
PY
      (cd "$WORK" && cargo build --release -p lens -p flat)
      status=$?
    fi
  fi
  echo "EXIT:$status"
} >"$LOG" 2>&1 || true

status="$(tail -n 1 "$LOG" | sed -n 's/EXIT://p')"
if [[ "${status:-1}" == "0" ]]; then
  if [[ -x "${SHARE}/ff-tracking-vulkan/target/release/lens" ]]; then
    bin="${SHARE}/ff-tracking-vulkan/target/release/lens"
    label="ff-tracking (Skia Vulkan)"
  else
    bin="${SRC}/target/release/lens"
    label="ff-tracking (Skia Metal)"
  fi
  python3 - "$NOTE" "$bin" "$label" <<'PY'
import json, sys
path, binary, label = sys.argv[1:]
note = (
    f"{label} built at {binary}. The upstream lens films its own glyph HUD, "
    "so pointing a clip at the Tracker card still uses the OpenCV lens. "
    "The binary can render the upstream six-second film."
)
open(path, "w").write(json.dumps({"id": "ff-tracking", "label": label, "binary": binary, "note": note}))
PY
  echo "ff-tracking binary: $bin"
  exit 0
fi

python3 - "$NOTE" <<'PY'
import json, sys
note = (
    "ff-tracking did not build on this machine. The published crate selects Skia Metal "
    "for every non-Windows target. A Vulkan retry was attempted when this is Linux. "
    "The Tracker card uses the OpenCV + ffmpeg lens (twelve looks, brackets, lock, tear)."
)
open(sys.argv[1], "w").write(json.dumps({"id": "opencv-ffmpeg", "label": "OpenCV tracker + ffmpeg lens", "note": note}))
PY
echo "ff-tracking did not build. OpenCV lens will be used. See $LOG"
exit 0

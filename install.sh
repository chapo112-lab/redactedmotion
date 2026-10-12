#!/usr/bin/env bash
# One command for macOS (Apple silicon or Intel) and Linux (Ubuntu, Zorin, and friends).
set -euo pipefail

ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT"
OS="$(uname -s)"

echo "redactedMotion install on ${OS} $(uname -m)"

if ! command -v uv >/dev/null 2>&1; then
  curl -LsSf https://astral.sh/uv/install.sh | sh
fi
if [[ -f "${HOME}/.local/bin/env" ]]; then
  # shellcheck disable=SC1091
  source "${HOME}/.local/bin/env"
fi
export PATH="${HOME}/.local/bin:${PATH}"

if ! command -v ffmpeg >/dev/null 2>&1; then
  echo "Installing ffmpeg…"
  if [[ "$OS" == "Darwin" ]]; then
    if command -v brew >/dev/null 2>&1; then
      brew install ffmpeg
    else
      echo "Install ffmpeg (brew install ffmpeg) and run this again."
      exit 1
    fi
  elif command -v apt-get >/dev/null 2>&1; then
    sudo apt-get update
    sudo apt-get install -y ffmpeg
  elif command -v dnf >/dev/null 2>&1; then
    sudo dnf install -y ffmpeg
  else
    echo "Install ffmpeg, then run this again."
    exit 1
  fi
fi

uv python install 3.13
uv venv --python 3.13 "$ROOT/.venv"
uv pip install -p "$ROOT/.venv/bin/python" -r "$ROOT/requirements.txt"
"$ROOT/.venv/bin/manimgx" --version

if ! command -v npm >/dev/null 2>&1; then
  echo "Node.js 20+ is required for the UI. Install it, then run ./install.sh again."
  exit 1
fi
(cd "$ROOT/frontend" && npm install && npm run build)

mkdir -p "${HOME}/.local/bin" "${HOME}/Moshes/motion" "${HOME}/Moshes/media"
ln -sfn "$ROOT/bin/motion" "${HOME}/.local/bin/motion"
chmod +x "$ROOT/bin/motion" "$ROOT/install.sh"

# docs/guide.pdf ships in the repo; install.sh leaves it alone so git pull stays clean.

echo
echo "Studio is installed. Open a new terminal if 'motion' is not found, then run:"
echo "  motion"
echo
echo "Trying ff-tracking next. This can take a long time and is optional."
echo "If it fails, the Tracker card still works with the OpenCV lens."
bash "$ROOT/scripts/build_ff_tracking.sh" || true

bash "$ROOT/launchers/install-launchers.sh" || echo "(Desktop launchers were not installed; run bash launchers/install-launchers.sh)"

echo
echo "Done. Run: motion, or double-click Start redactedMotion on the Desktop."
echo "Films go to ~/Moshes/motion. Send to redactedMosh copies into ~/Moshes/media."

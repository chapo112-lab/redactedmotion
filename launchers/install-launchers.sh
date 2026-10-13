#!/bin/bash
# Installs double-click launchers for the redacted suite (redactedMosh,
# redactedClip, redactedMotion, redactedGlyph, and all of them as "redacted Suite") plus Stop.
#   bash launchers/install-launchers.sh            # install / refresh
#   bash launchers/install-launchers.sh --remove   # take them off again
# Mac: small .app bundles on the Desktop. Linux (Zorin, Ubuntu): .desktop files
# on the Desktop and in the app menu, marked trusted.
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
SHARE="$HOME/.local/share/redacted"
OS="$(uname -s)"
NAMES=("redactedMosh:mosh" "redactedClip:clip" "redactedMotion:motion" "redactedGlyph:glyph" "redacted Suite:suite")

if [[ "$OS" == Darwin ]]; then
	DESK="$HOME/Desktop"
else
	DESK="$(xdg-user-dir DESKTOP 2>/dev/null || echo "$HOME/Desktop")"
fi
APPS="$HOME/.local/share/applications"

remove() {
	for pair in "${NAMES[@]}"; do
		name="${pair%%:*}"; key="${pair##*:}"
		rm -rf "$DESK/Start $name.app" "$DESK/redacted-$key.desktop" "$APPS/redacted-$key.desktop"
	done
	rm -rf "$DESK/Stop redacted Suite.app" "$DESK/Update redacted Suite.app" "$DESK/redacted-stop.desktop" "$APPS/redacted-stop.desktop"
	echo "Launchers removed."
}
[[ "${1:-}" == --remove ]] && { remove; exit 0; }

mkdir -p "$SHARE" "$HOME/Moshes/logs" "$HOME/.config/redacted"
# Replace, never overwrite in place: the launcher may be running this installer.
cp "$HERE/redacted.sh" "$SHARE/redacted.sh.new"
chmod +x "$SHARE/redacted.sh.new"
mv -f "$SHARE/redacted.sh.new" "$SHARE/redacted.sh"
cp "$HERE/icon.png" "$SHARE/icon.png"

# Remember where this repo lives (the launcher also finds ~/OpenMosh, ~/openmosh, ...).
REPO="$(cd "$HERE/.." && pwd)"
case "$(git -C "$REPO" remote get-url origin 2>/dev/null || git -C "$REPO" remote get-url gh 2>/dev/null || basename "$REPO")" in
	*openmosh*|*OpenMosh*) echo "$REPO" >"$HOME/.config/redacted/mosh.path" ;;
	*redactedclip*|*redactedClip*) echo "$REPO" >"$HOME/.config/redacted/clip.path" ;;
	*redactedmotion*|*redactedMotion*) echo "$REPO" >"$HOME/.config/redacted/motion.path" ;;
	*redactedglyph*|*redactedGlyph*) echo "$REPO" >"$HOME/.config/redacted/glyph.path" ;;
esac

mac_app() { # mac_app "<App name>" "<args to redacted.sh>"
	local app="$DESK/$1.app"
	rm -rf "$app"
	mkdir -p "$app/Contents/MacOS" "$app/Contents/Resources"
	cat >"$app/Contents/MacOS/run" <<RUN
#!/bin/bash
exec "\$HOME/.local/share/redacted/redacted.sh" $2
RUN
	chmod +x "$app/Contents/MacOS/run"
	cat >"$app/Contents/Info.plist" <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>CFBundleName</key><string>$1</string>
<key>CFBundleIdentifier</key><string>com.redacted.launcher.$(echo "$1" | tr -cd 'A-Za-z0-9')</string>
<key>CFBundleExecutable</key><string>run</string>
<key>CFBundleIconFile</key><string>icon</string>
<key>CFBundlePackageType</key><string>APPL</string>
<key>CFBundleShortVersionString</key><string>1.0</string>
<key>LSUIElement</key><true/>
</dict></plist>
PLIST
	[[ -f "$SHARE/icon.icns" ]] && cp "$SHARE/icon.icns" "$app/Contents/Resources/icon.icns"
	touch "$app"
}

linux_entry() { # linux_entry key "Name" "args" [with-actions]
	local file="redacted-$1.desktop" body
	body="[Desktop Entry]
Type=Application
Version=1.0
Name=$( [[ "$1" == stop ]] && echo "$2" || echo "Start $2")
Comment=Start $2 in the browser (log: ~/Moshes/logs)
Exec=$SHARE/redacted.sh $3
Icon=$SHARE/icon.png
Terminal=false
Categories=AudioVideo;Video;
StartupNotify=false"
	if [[ "$1" != stop ]]; then
		body="$body
Actions=update;stop;

[Desktop Action update]
Name=Update (git pull) and start
Exec=$SHARE/redacted.sh $3 --pull

[Desktop Action stop]
Name=Stop
Exec=$SHARE/redacted.sh stop ${3#start }"
	fi
	mkdir -p "$APPS" "$DESK"
	for dest in "$APPS/$file" "$DESK/$file"; do
		printf '%s\n' "$body" >"$dest"
		chmod +x "$dest"
		gio set "$dest" metadata::trusted true 2>/dev/null || true
	done
}

if [[ "$OS" == Darwin ]]; then
	if command -v sips >/dev/null && command -v iconutil >/dev/null; then
		tmp="$(mktemp -d)/icon.iconset"; mkdir -p "$tmp"
		for s in 16 32 128 256; do
			sips -z $s $s "$SHARE/icon.png" --out "$tmp/icon_${s}x${s}.png" >/dev/null
			sips -z $((s * 2)) $((s * 2)) "$SHARE/icon.png" --out "$tmp/icon_${s}x${s}@2x.png" >/dev/null
		done
		iconutil -c icns "$tmp" -o "$SHARE/icon.icns" 2>/dev/null || true
	fi
	for pair in "${NAMES[@]}"; do
		mac_app "Start ${pair%%:*}" "start ${pair##*:}"
	done
	mac_app "Update redacted Suite" "start suite --pull"
	mac_app "Stop redacted Suite" "stop suite"
	echo "Launchers are on your Desktop: Start redactedMosh / redactedClip / redactedMotion / redactedGlyph / redacted Suite, Update redacted Suite, Stop redacted Suite."
	echo "The first time, macOS may ask; right-click the app and pick Open."
else
	for pair in "${NAMES[@]}"; do
		linux_entry "${pair##*:}" "${pair%%:*}" "start ${pair##*:}"
	done
	linux_entry stop "Stop redacted Suite" "stop suite"
	update-desktop-database "$APPS" 2>/dev/null || true
	command -v zenity >/dev/null 2>&1 || command -v notify-send >/dev/null 2>&1 || echo "Tip: sudo apt install zenity  (for error pop-ups)"
	echo "Launchers are on your Desktop and in the app menu. Right-click one for Update and start, or Stop."
	echo "If the Desktop shows them as untrusted, right-click and pick Allow Launching."
fi
echo "Logs: ~/Moshes/logs/<app>.log    Status: ~/.local/share/redacted/redacted.sh status"

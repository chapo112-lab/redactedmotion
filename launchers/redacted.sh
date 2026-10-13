#!/bin/bash
# redacted suite launcher (same file in openmosh, redactedclip, redactedmotion and redactedglyph).
#   redacted.sh start mosh|clip|motion|glyph|suite [--pull]
#   redacted.sh stop  mosh|clip|motion|glyph|suite
#   redacted.sh status
# Finds each app's folder, frees its port, builds what changed, starts it in the
# background with a log in ~/Moshes/logs/<app>.log, waits for the port, opens the browser.

# Desktop launchers start with a bare PATH (no ~/.bun/bin, no nvm, no Homebrew).
export PATH="$HOME/.bun/bin:$HOME/.local/bin:$HOME/.cargo/bin:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin:$PATH"
for d in "$HOME"/.nvm/versions/node/*/bin "$HOME"/.volta/bin "$HOME"/.local/share/fnm/aliases/default/bin; do
	[[ -d "$d" ]] && PATH="$d:$PATH"
done
export PATH

LOGS="$HOME/Moshes/logs"
mkdir -p "$LOGS"
OS="$(uname -s)"

app_label() { case "$1" in mosh) echo redactedMosh ;; clip) echo redactedClip ;; motion) echo redactedMotion ;; glyph) echo redactedGlyph ;; esac; }
app_port() { case "$1" in mosh) echo "${REDACTED_MOSH_PORT:-5173}" ;; clip) echo "${REDACTED_CLIP_PORT:-8765}" ;; motion) echo "${MOTION_API_PORT:-8741}" ;; glyph) echo "${REDACTED_GLYPH_PORT:-8790}" ;; esac; }
app_repo() { case "$1" in mosh) echo openmosh ;; clip) echo redactedclip ;; motion) echo redactedmotion ;; glyph) echo redactedglyph ;; esac; }

# Folder names Kevin has used: ~/OpenMosh on the Mac, ~/openmosh on the PC, etc.
find_dir() {
	local app="$1" repo name cand
	repo="$(app_repo "$app")"
	local saved="$HOME/.config/redacted/$app.path"
	if [[ -f "$saved" ]]; then
		cand="$(cat "$saved")"
		[[ -d "$cand/.git" ]] && { echo "$cand"; return 0; }
	fi
	case "$app" in
		mosh) names="OpenMosh openmosh openMosh Openmosh redactedMosh redactedmosh" ;;
		clip) names="redactedClip redactedclip RedactedClip" ;;
		motion) names="redactedMotion redactedmotion RedactedMotion" ;;
		glyph) names="redactedGlyph redactedglyph RedactedGlyph" ;;
	esac
	for base in "$HOME" "$HOME/Projects" "$HOME/projects" "$HOME/code" "$HOME/Code" "$HOME/dev" "$HOME/Developer" "$HOME/src" "$HOME/Documents" "$HOME/Desktop" "$HOME/Documents/GitHub"; do
		for name in $names; do
			cand="$base/$name"
			[[ -d "$cand/.git" ]] && { echo "$cand"; return 0; }
		done
	done
	# Last try: any clone of the repo two levels down.
	while IFS= read -r cfg; do
		if grep -qi "$repo" "$cfg" 2>/dev/null; then
			dirname "$(dirname "$cfg")"
			return 0
		fi
	done < <(find "$HOME" -maxdepth 4 -path '*/.git/config' -not -path '*/node_modules/*' 2>/dev/null)
	return 1
}

say_error() {
	local title="$1" body="$2"
	echo "ERROR: $title" >&2
	echo "$body" >&2
	if [[ "$OS" == Darwin ]]; then
		local esc=${body//\\/\\\\}
		esc=${esc//\"/\\\"}
		osascript -e "display dialog \"$esc\" with title \"$title\" buttons {\"OK\"} default button 1 with icon stop" >/dev/null 2>&1
	elif command -v zenity >/dev/null 2>&1; then
		zenity --error --title="$title" --no-markup --width=640 --text="$body" >/dev/null 2>&1
	elif command -v notify-send >/dev/null 2>&1; then
		notify-send -u critical "$title" "$body"
	elif command -v xmessage >/dev/null 2>&1; then
		xmessage -center "$title"$'\n\n'"$body"
	fi
}

say_info() {
	echo "$2"
	if [[ "$OS" != Darwin ]] && command -v notify-send >/dev/null 2>&1; then
		notify-send -i "$HOME/.local/share/redacted/icon.png" "$1" "$2" 2>/dev/null
	fi
}

port_pids() {
	local port="$1"
	if command -v lsof >/dev/null 2>&1; then
		lsof -nP -t -iTCP:"$port" -sTCP:LISTEN 2>/dev/null
	elif command -v ss >/dev/null 2>&1; then
		ss -ltnpH "sport = :$port" 2>/dev/null | grep -o 'pid=[0-9]*' | cut -d= -f2
	elif command -v fuser >/dev/null 2>&1; then
		fuser "$port/tcp" 2>/dev/null
	fi | sort -u
}

port_up() { curl -s -o /dev/null --max-time 2 "http://127.0.0.1:$1/"; }

free_port() {
	local port="$1" pids pid
	pids="$(port_pids "$port")"
	[[ -z "$pids" ]] && return 0
	for pid in $pids; do
		kill "$pid" 2>/dev/null
		pkill -P "$pid" 2>/dev/null
	done
	for _ in $(seq 1 20); do
		[[ -z "$(port_pids "$port")" ]] && return 0
		sleep 0.25
	done
	for pid in $(port_pids "$port"); do kill -9 "$pid" 2>/dev/null; done
	sleep 0.5
	[[ -z "$(port_pids "$port")" ]]
}

stale() { # stale <stamp-file> <path>... : true if any path is newer than the stamp
	local stamp="$1"; shift
	[[ -e "$stamp" ]] || return 0
	[[ -n "$(find "$@" -newer "$stamp" -type f -not -path '*/node_modules/*' -print -quit 2>/dev/null)" ]]
}

# Chrome first on a Mac: Safari can drop the on-screen overlays. Falls back to the default browser.
mac_chrome() {
	local app
	for app in "/Applications/Google Chrome.app" "$HOME/Applications/Google Chrome.app"; do
		[[ -d "$app" ]] && { echo "$app"; return 0; }
	done
	return 1
}

open_url() {
	if [[ "$OS" == Darwin ]]; then
		local chrome
		if [[ "${REDACTED_BROWSER:-}" != default ]] && chrome="$(mac_chrome)"; then
			open -a "$chrome" "$1" || open "$1"
		else
			open "$1"
		fi
	else (xdg-open "$1" >/dev/null 2>&1 || sensible-browser "$1" >/dev/null 2>&1) & fi
}

hash_files() { # hash_files <file>... : one checksum over whichever files exist
	local f
	for f in "$@"; do [[ -f "$f" ]] && { printf '%s\n' "$f"; cat "$f"; }; done |
		{ if command -v shasum >/dev/null 2>&1; then shasum -a 256; elif command -v sha256sum >/dev/null 2>&1; then sha256sum; else cksum; fi; } | cut -d' ' -f1
}

missing_deps() { # missing_deps <dir> : prints package.json dependencies absent from node_modules
	local dir="$1" js
	js='const fs=require("fs"),path=require("path");const d=process.argv[process.argv.length-1];
const p=JSON.parse(fs.readFileSync(path.join(d,"package.json"),"utf8"));
for(const n of Object.keys({...(p.dependencies||{}),...(p.devDependencies||{})}))
 if(!fs.existsSync(path.join(d,"node_modules",n,"package.json")))console.log(n);'
	if command -v node >/dev/null 2>&1; then node -e "$js" -- "$dir"
	elif command -v bun >/dev/null 2>&1; then bun -e "$js" -- "$dir"
	else echo "(no node or bun to check)"; fi
}

ensure_js_deps() { # ensure_js_deps <dir> <bun|npm> : install when manifests changed or a dependency is missing
	local dir="$1" tool="$2" stamp="$1/node_modules/.redacted-deps" want have miss reason=""
	[[ -f "$dir/package.json" ]] || return 0
	command -v "$tool" >/dev/null 2>&1 || {
		echo "ERROR: $tool isn't installed or isn't on PATH, so the packages in $dir can't be installed."
		[[ "$tool" == bun ]] && echo "Install it with: curl -fsSL https://bun.sh/install | bash" || echo "Install Node.js from https://nodejs.org"
		return 1
	}
	want="$(hash_files "$dir/package.json" "$dir/bun.lock" "$dir/bun.lockb" "$dir/package-lock.json")"
	have="$(cat "$stamp" 2>/dev/null)"
	if [[ ! -d "$dir/node_modules" ]]; then reason="node_modules is missing"
	elif [[ "$want" != "$have" ]]; then reason="package.json or the lockfile changed since the last install"
	else
		miss="$(missing_deps "$dir")"
		[[ -n "$miss" ]] && reason="missing packages: $(echo $miss)"
	fi
	if [[ -z "$reason" ]]; then echo "== packages up to date ($dir)"; return 0; fi
	echo "== $tool install in $dir ($reason)"
	if ! (cd "$dir" && "$tool" install); then
		echo "ERROR: '$tool install' failed in $dir. See the lines above. To retry by hand, run:"
		echo "cd \"$dir\" && $tool install"
		return 1
	fi
	miss="$(missing_deps "$dir")"
	if [[ -n "$miss" ]]; then
		echo "ERROR: after '$tool install' these packages are still missing in $dir: $(echo $miss)"
		echo "Try: cd \"$dir\" && rm -rf node_modules && $tool install"
		return 1
	fi
	printf '%s\n' "$want" >"$stamp"
	echo "== $tool install finished"
}

prepare() { # install / build steps after a pull
	local app="$1" dir="$2"
	case "$app" in
		mosh | glyph)
			ensure_js_deps "$dir" bun || return 1
			;;
		clip)
			command -v uv >/dev/null 2>&1 || { echo "uv isn't installed. Run bash install.sh in $dir."; return 1; }
			if [[ -f "$dir/web/package.json" ]] && command -v npm >/dev/null 2>&1; then ensure_js_deps "$dir/web" npm || return 1; fi
			if stale "$dir/web/dist/index.html" "$dir/web/src" "$dir/web/package.json" "$dir/web/index.html"; then
				command -v npm >/dev/null 2>&1 || { echo "npm (Node.js) isn't on PATH, so the UI can't be rebuilt."; return 1; }
				echo "== building the UI"
				(cd "$dir/web" && npm run build) || return 1
			fi
			;;
		motion)
			[[ -x "$dir/.venv/bin/python" ]] || { echo "Run ./install.sh in $dir first."; return 1; }
			if [[ -f "$dir/frontend/package.json" ]] && command -v npm >/dev/null 2>&1; then ensure_js_deps "$dir/frontend" npm || return 1; fi
			if stale "$dir/frontend/dist/index.html" "$dir/frontend/src" "$dir/frontend/package.json" "$dir/frontend/index.html"; then
				command -v npm >/dev/null 2>&1 || { echo "npm (Node.js) isn't on PATH, so the UI can't be rebuilt."; return 1; }
				echo "== building the UI"
				(cd "$dir/frontend" && npm run build) || return 1
			fi
			if stale "$dir/.venv/.redacted-stamp" "$dir/requirements.txt"; then
				echo "== python packages"
				if command -v uv >/dev/null 2>&1; then
					uv pip install -q --python "$dir/.venv/bin/python" -r "$dir/requirements.txt"
				else
					"$dir/.venv/bin/python" -m pip install -q -r "$dir/requirements.txt"
				fi && touch "$dir/.venv/.redacted-stamp" || echo "(python packages did not update; starting anyway)"
			fi
			;;
	esac
}

run_cmd() {
	local app="$1" port="$2"
	case "$app" in
		mosh) echo "bun run dev --host 127.0.0.1 --port $port --strictPort" ;;
		clip) echo "uv run redactedclip serve --host 127.0.0.1 --port $port" ;;
		motion) echo "env MOTION_API_PORT=$port bin/motion" ;;
		glyph) echo "bun run dev --host 127.0.0.1 --port $port --strictPort" ;;
	esac
}

start_one() {
	local app="$1" pull="$2" open_it="${3:-1}"
	local label port dir log
	label="$(app_label "$app")"; port="$(app_port "$app")"; log="$LOGS/$app.log"
	if ! dir="$(find_dir "$app")" && [[ "$app" == glyph ]]; then
		# New in the suite: fetch it once, next to redactedMosh (or in ~).
		local home_dir; home_dir="$(dirname "$(find_dir mosh 2>/dev/null || echo "$HOME/x")")"
		echo "== cloning redactedGlyph into $home_dir/redactedglyph" >>"$log"
		if GIT_TERMINAL_PROMPT=0 git clone https://github.com/chapo112-lab/redactedglyph.git "$home_dir/redactedglyph" >>"$log" 2>&1; then
			dir="$home_dir/redactedglyph"
		else
			say_error "redactedGlyph didn't start" "I couldn't download redactedGlyph. In Terminal, run:
cd \"$home_dir\" && gh repo clone chapo112-lab/redactedglyph
then try again."
			return 1
		fi
	fi
	if [[ -z "$dir" ]] && ! dir="$(find_dir "$app")"; then
		say_error "$label didn't start" "I couldn't find the $label folder (looked for ~/$(app_repo "$app") and similar).
Put its path in ~/.config/redacted/$app.path and try again."
		return 1
	fi
	mkdir -p "$HOME/.config/redacted"; echo "$dir" >"$HOME/.config/redacted/$app.path"
	{
		echo "=== $label  $(date '+%Y-%m-%d %H:%M:%S %Z')  $dir  port $port"
		echo "PATH=$PATH"
	} >"$log"
	echo "Starting $label from $dir"
	if ! free_port "$port"; then
		say_error "$label didn't start" "Port $port is held by a process I couldn't stop:
$(for p in $(port_pids "$port"); do ps -o pid=,command= -p "$p" 2>/dev/null; done)"
		return 1
	fi
	if [[ "$pull" == 1 ]]; then
		echo "== git pull" >>"$log"
		local before after
		before="$(cd "$dir" && git rev-parse --short HEAD 2>/dev/null)"
		(cd "$dir" && git pull --ff-only) >>"$log" 2>&1 || echo "(git pull failed; starting the copy on disk)" >>"$log"
		after="$(cd "$dir" && git rev-parse --short HEAD 2>/dev/null)"
		echo "== version: ${before:-?} -> ${after:-?}" >>"$log"
		if [[ "$app" == mosh && "$before" != "$after" ]]; then
			# New code: drop Vite's pre-bundled module cache so nothing old is served.
			rm -rf "$dir/node_modules/.vite" "$dir/node_modules/.vite-temp"
			echo "== cleared the Vite cache" >>"$log"
		fi
		# Keep the installed launcher in step with the repo (used from the next start).
		# Only redactedMosh's copy counts: the other repos can carry older copies,
		# and pulling them after Mosh would undo the update.
		local self="$HOME/.local/share/redacted/redacted.sh"
		if [[ "$app" == mosh && -f "$dir/launchers/redacted.sh" && -f "$self" ]] && ! cmp -s "$dir/launchers/redacted.sh" "$self"; then
			cp "$dir/launchers/redacted.sh" "$self.new" && chmod +x "$self.new" && mv -f "$self.new" "$self" &&
				echo "== refreshed the launcher script" >>"$log"
		fi
	fi
	if ! prepare "$app" "$dir" >>"$log" 2>&1; then
		say_error "$label didn't start" "Setup failed. Last lines of $log:

$(tail -n 15 "$log")"
		return 1
	fi
	echo "== start: $(run_cmd "$app" "$port")" >>"$log"
	local runner=(nohup)
	command -v setsid >/dev/null 2>&1 && runner=(setsid nohup)
	cd "$dir" || return 1
	"${runner[@]}" bash -c "exec $(run_cmd "$app" "$port")" </dev/null >>"$log" 2>&1 &
	local pid=$! i
	disown "$pid" 2>/dev/null
	cd - >/dev/null || true
	for i in $(seq 1 180); do
		if port_up "$port"; then
			echo "$label is up: http://127.0.0.1:$port/"
			[[ "$open_it" == 1 ]] && open_url "http://127.0.0.1:$port/"
			return 0
		fi
		kill -0 "$pid" 2>/dev/null || { sleep 0.5; port_up "$port" || break; }
		sleep 0.5
	done
	say_error "$label didn't start" "Nothing answered on port $port. Last lines of $log:

$(tail -n 15 "$log")"
	return 1
}

stop_one() {
	local app="$1" label port
	label="$(app_label "$app")"; port="$(app_port "$app")"
	if [[ -z "$(port_pids "$port")" ]]; then echo "$label wasn't running."; return 0; fi
	if [[ "$app" == motion ]]; then free_port "${MOTION_UI_PORT:-8742}"; fi
	free_port "$port" && echo "Stopped $label (port $port)."
}

# Desktop icons for apps added to the suite later (redactedGlyph): add them once, quietly.
ensure_icons() {
	local have=1 mdir
	if [[ "$OS" == Darwin ]]; then [[ -d "$HOME/Desktop/Start redactedGlyph.app" ]] || have=0
	else [[ -f "$HOME/.local/share/applications/redacted-glyph.desktop" ]] || have=0; fi
	[[ "$have" == 1 ]] && return 0
	mdir="$(find_dir mosh 2>/dev/null)" || return 0
	grep -q glyph "$mdir/launchers/install-launchers.sh" 2>/dev/null || return 0
	bash "$mdir/launchers/install-launchers.sh" >>"$LOGS/launchers.log" 2>&1 || true
}

cmd="${1:-start}"; target="${2:-mosh}"; pull=0
for a in "$@"; do [[ "$a" == --pull ]] && pull=1; done
case "$target" in suite | all) apps="mosh clip motion glyph" ;; mosh | clip | motion | glyph) apps="$target" ;; *) echo "Unknown app: $target"; exit 2 ;; esac

case "$cmd" in
	start)
		ensure_icons
		ok=0; failed=""
		for app in $apps; do
			if [[ "$target" == suite || "$target" == all ]]; then
				start_one "$app" "$pull" 0 && ok=$((ok + 1)) || failed="$failed $(app_label "$app")"
			else
				start_one "$app" "$pull" 1 || exit 1
			fi
		done
		if [[ "$target" == suite || "$target" == all ]]; then
			for app in $apps; do port_up "$(app_port "$app")" && open_url "http://127.0.0.1:$(app_port "$app")/"; done
			[[ -n "$failed" ]] && exit 1
		fi
		;;
	stop)
		for app in $apps; do stop_one "$app"; done
		say_info "redacted" "Stopped: $(for a in $apps; do printf '%s ' "$(app_label "$a")"; done)"
		;;
	status)
		for app in mosh clip motion glyph; do
			port="$(app_port "$app")"
			if port_up "$port"; then s="running"; else s="stopped"; fi
			printf '%-15s %-8s port %-5s %s\n' "$(app_label "$app")" "$s" "$port" "$(find_dir "$app" 2>/dev/null || echo 'folder not found')"
		done
		;;
	*) echo "Use: redacted.sh start|stop|status mosh|clip|motion|glyph|suite [--pull]"; exit 2 ;;
esac

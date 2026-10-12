#!/bin/bash
# redacted suite launcher (same file in openmosh, redactedclip and redactedmotion).
#   redacted.sh start mosh|clip|motion|suite [--pull]
#   redacted.sh stop  mosh|clip|motion|suite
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

app_label() { case "$1" in mosh) echo redactedMosh ;; clip) echo redactedClip ;; motion) echo redactedMotion ;; esac; }
app_port() { case "$1" in mosh) echo "${REDACTED_MOSH_PORT:-5173}" ;; clip) echo "${REDACTED_CLIP_PORT:-8765}" ;; motion) echo "${MOTION_API_PORT:-8741}" ;; esac; }
app_repo() { case "$1" in mosh) echo openmosh ;; clip) echo redactedclip ;; motion) echo redactedmotion ;; esac; }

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

open_url() {
	if [[ "$OS" == Darwin ]]; then open "$1"; else (xdg-open "$1" >/dev/null 2>&1 || sensible-browser "$1" >/dev/null 2>&1) & fi
}

prepare() { # install / build steps after a pull
	local app="$1" dir="$2"
	case "$app" in
		mosh)
			command -v bun >/dev/null 2>&1 || { echo "bun isn't installed (https://bun.sh)."; return 1; }
			if stale "$dir/node_modules/.redacted-stamp" "$dir/package.json" "$dir/bun.lock"; then
				echo "== bun install"
				(cd "$dir" && bun install) || return 1
				touch "$dir/node_modules/.redacted-stamp"
			fi
			;;
		clip)
			command -v uv >/dev/null 2>&1 || { echo "uv isn't installed. Run bash install.sh in $dir."; return 1; }
			if stale "$dir/web/dist/index.html" "$dir/web/src" "$dir/web/package.json" "$dir/web/index.html"; then
				command -v npm >/dev/null 2>&1 || { echo "npm (Node.js) isn't on PATH, so the UI can't be rebuilt."; return 1; }
				echo "== building the UI"
				(cd "$dir/web" && { [[ -d node_modules ]] && ! stale node_modules/.package-lock.json package.json || npm install; } && npm run build) || return 1
			fi
			;;
		motion)
			[[ -x "$dir/.venv/bin/python" ]] || { echo "Run ./install.sh in $dir first."; return 1; }
			if stale "$dir/frontend/dist/index.html" "$dir/frontend/src" "$dir/frontend/package.json" "$dir/frontend/index.html"; then
				command -v npm >/dev/null 2>&1 || { echo "npm (Node.js) isn't on PATH, so the UI can't be rebuilt."; return 1; }
				echo "== building the UI"
				(cd "$dir/frontend" && { [[ -d node_modules ]] && ! stale node_modules/.package-lock.json package.json || npm install; } && npm run build) || return 1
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
	esac
}

start_one() {
	local app="$1" pull="$2" open_it="${3:-1}"
	local label port dir log
	label="$(app_label "$app")"; port="$(app_port "$app")"; log="$LOGS/$app.log"
	if ! dir="$(find_dir "$app")"; then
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
		(cd "$dir" && git pull --ff-only) >>"$log" 2>&1 || echo "(git pull failed; starting the copy on disk)" >>"$log"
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

cmd="${1:-start}"; target="${2:-mosh}"; pull=0
for a in "$@"; do [[ "$a" == --pull ]] && pull=1; done
case "$target" in suite | all) apps="mosh clip motion" ;; mosh | clip | motion) apps="$target" ;; *) echo "Unknown app: $target"; exit 2 ;; esac

case "$cmd" in
	start)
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
		for app in mosh clip motion; do
			port="$(app_port "$app")"
			if port_up "$port"; then s="running"; else s="stopped"; fi
			printf '%-15s %-8s port %-5s %s\n' "$(app_label "$app")" "$s" "$port" "$(find_dir "$app" 2>/dev/null || echo 'folder not found')"
		done
		;;
	*) echo "Use: redacted.sh start|stop|status mosh|clip|motion|suite [--pull]"; exit 2 ;;
esac

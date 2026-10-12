# Launchers

Double-click launchers for the whole redacted suite. The same files are in openmosh,
redactedclip and redactedmotion; whichever repo installs last wins.

    bash launchers/install-launchers.sh          # install or refresh
    bash launchers/install-launchers.sh --remove

Each launcher runs `~/.local/share/redacted/redacted.sh`:

- finds the app folder (`~/OpenMosh`, `~/openmosh`, `~/redactedclip`, ... or the path saved in `~/.config/redacted/<app>.path`)
- stops whatever is still holding the port (5173 mosh, 8765 clip, 8741 motion)
- with Update: `git pull --ff-only`
- reinstalls / rebuilds only what changed (`bun install`, the clip and motion UIs)
- starts the server in the background, log in `~/Moshes/logs/<app>.log`
- waits for the port, then opens the browser; on failure shows the last 15 log lines (osascript on Mac, zenity or notify-send on Linux)

From a terminal: `~/.local/share/redacted/redacted.sh start|stop|status mosh|clip|motion|suite [--pull]`.

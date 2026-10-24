# Restart guard (24 Oct 2026, D-2026-10-24-13), sourced by the chains: a chain re-run after a kill must not re-push a kernel
# whose latest version is already running / queued / complete (the 24 Oct ~04:30 UTC console-close killed every chain).
# needs_push_dir <cli words...> <kernel dir>: exit 0 = push (no such kernel yet, or its latest version errored / was
# cancelled), 1 = skip. A failed status call returns 0 (push), the pre-guard behaviour.
needs_push_dir() {
  local dir="${@: -1}" id s
  id=$(/c/Users/Rafi/Desktop/ENVEDA-CASMI/.venv/Scripts/python.exe -c "import json, sys; print(json.load(open(sys.argv[1] + '/kernel-metadata.json'))['id'])" "$dir" 2>/dev/null)
  [ -n "$id" ] || return 0
  s=$("${@:1:$#-1}" kernels status "$id" 2>&1 | tail -1)
  case "$s" in *RUNNING*|*QUEUED*|*COMPLETE*) return 1 ;; *) return 0 ;; esac
}

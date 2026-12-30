#!/bin/sh
# Copies the skills in this repo into your Claude Code and Codex skill folders. Nothing else.
# Usage: ./install.sh                  add every skill, for both tools. A skill you already have is left alone
#        ./install.sh claude           Claude Code only
#        ./install.sh codex            Codex only
#        ./install.sh update           replace the skills you already have with the ones here. Your old copy is moved to a backup folder
#        ./install.sh update claude    the same, one tool only (or: update codex)
set -eu
here="$(cd "$(dirname "$0")" && pwd)"
mode=add
if [ "${1:-}" = update ]; then mode=update; shift; fi
want="${1:-both}"
case "$want" in
  both|claude|codex) ;;
  *) echo "I do not know '$want'. Use: ./install.sh [update] [claude|codex]. Nothing was changed." >&2; exit 2 ;;
esac
stamp="$(date +%Y-%m-%d-%H%M%S)-$$"
added=0; kept=0; updated=0; same=0
add() {
  mkdir -p "$1"
  for d in "$here"/skills/*/; do
    name="$(basename "$d")"
    if [ -e "$1/$name" ] || [ -L "$1/$name" ]; then echo "  kept your existing $1/$name (to replace it: ./install.sh update)"; kept=$((kept + 1))
    else cp -R "$d" "$1/$name"; echo "  added $1/$name"; added=$((added + 1)); fi
  done
}
update() {
  for d in "$here"/skills/*/; do
    name="$(basename "$d")"
    if [ ! -e "$1/$name" ] && [ ! -L "$1/$name" ]; then continue; fi
    if diff -r -x __pycache__ "$d" "$1/$name" >/dev/null 2>&1; then same=$((same + 1)); continue; fi
    back="$1-backup/$stamp"
    mkdir -p "$back"
    cp -R "$d" "$back/.new-$name"            # copy first, so a full disk cannot leave you without the skill
    mv "$1/$name" "$back/$name"
    mv "$back/.new-$name" "$1/$name"
    echo "  updated $1/$name (your old copy: $back/$name)"; updated=$((updated + 1))
  done
}
if [ "$want" != codex ]; then echo "Claude Code:"; $mode "$HOME/.claude/skills"; fi
if [ "$want" != claude ]; then echo "Codex:"; $mode "$HOME/.agents/skills"; if [ $mode = update ]; then update "$HOME/.codex/skills"; fi; fi
if [ $mode = update ]; then echo "Done: $updated updated, $same already current. Skills you do not have were not added: ./install.sh does that."
else echo "Done: $added added, $kept kept as they were. Open a new session and type / to see them."; fi

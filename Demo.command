#!/bin/sh
# Double-click in Finder, or run ./Demo.command from a terminal.
PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
export PATH
cd "$(dirname "$0")" || exit 1
python3 scripts/present.py "$@"
demo_status=$?
if [ -t 0 ]; then
  printf '\nPress Return to close this window. '
  read -r demo_answer
fi
exit "$demo_status"

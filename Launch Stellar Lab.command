#!/bin/bash
cd "$(dirname "$0")" || exit 1
export PATH="/Library/Frameworks/Python.framework/Versions/3.11/bin:/usr/local/bin:$PATH"
python3 app.py
status=$?
if [ "$status" -ne 0 ]; then
    echo "Launch failed. Check Python and dependencies."
    read -r -p "Press Enter to close."
fi
exit "$status"

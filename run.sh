#!/usr/bin/env bash
# Launch from the project environment that matches the bundled model.
set -euo pipefail
cd "$(dirname "$0")"
pin=$(sed -n 's/^scikit-learn==\([0-9.]*\)$/\1/p' requirements.txt)
for name in .venv311 .venv; do
    python="$name/bin/python"
    [ -x "$python" ] || continue
    installed=$("$python" -c 'from importlib.metadata import version; print(version("scikit-learn"))' 2>/dev/null || true)
    if [ "$installed" = "$pin" ]; then
        echo "Starting with $name (scikit-learn $pin)"
        exec "$python" -m backend
    fi
done
cat >&2 <<EOF
The bundled model requires scikit-learn $pin. From the project folder, run:
  python3.11 -m venv .venv311
  ./.venv311/bin/python -m pip install -r requirements-dev.txt
  ./run.sh
EOF
exit 1

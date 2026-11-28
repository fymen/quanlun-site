#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")/.."
python3 - <<'PYBUILD'
import shutil
from pathlib import Path

output = Path("public")
if output.exists():
    shutil.rmtree(output)
shutil.copytree("reader", output)
PYBUILD

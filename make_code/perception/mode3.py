#!/usr/bin/env python3
"""Go2前方カメラの環境認識 Mode 3。"""

from pathlib import Path
import sys

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from make_code.perception.src.perception_runtime import main as run_mode


def main(argv: list[str] | None = None) -> int:
    return run_mode(3, argv)


if __name__ == "__main__":
    sys.exit(main())

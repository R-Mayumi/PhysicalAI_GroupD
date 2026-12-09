#!/usr/bin/env python3
"""Go2本体の音声出力を単独で確認する（WebRTC / 既存SDKのDDS）。"""

from pathlib import Path
import sys

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from make_code.perception.src.go2_speaker import main


if __name__ == "__main__":
    sys.exit(main())

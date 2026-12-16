"""UbuntuのOpen JTalkをperception/dataへ展開する。システムへはインストールしない。"""
import hashlib
import json
from pathlib import Path
import subprocess
import urllib.request


DESTINATION = Path(__file__).resolve().parents[1] / "data" / "open_jtalk"
PACKAGES = ("open-jtalk", "libhtsengine1", "open-jtalk-mecab-naist-jdic",
            "hts-voice-nitech-jp-atr503-m001")
MIRROR = "https://jp.archive.ubuntu.com/ubuntu/"


def prepare() -> None:
    downloads = DESTINATION / ".packages"
    downloads.mkdir(parents=True, exist_ok=True)
    installed = []
    for package in PACKAGES:
        result = subprocess.run(["apt-cache", "show", package], capture_output=True,
                                text=True, check=True, timeout=15)
        stanza = result.stdout.split("\n\n", 1)[0]
        fields = dict(line.split(": ", 1) for line in stanza.splitlines()
                      if line and not line[0].isspace() and ": " in line)
        if fields.get("Package") != package or not all(
                field in fields for field in ("Filename", "SHA256", "Version")):
            raise RuntimeError(f"APTのパッケージ情報を取得できません：{package}")
        archive = downloads / Path(fields["Filename"]).name
        expected = fields["SHA256"]
        if not archive.is_file() or hashlib.sha256(archive.read_bytes()).hexdigest() != expected:
            print(f"取得：{package} {fields['Version']}", flush=True)
            temporary = archive.with_suffix(".partial")
            digest = hashlib.sha256()
            with urllib.request.urlopen(MIRROR + fields["Filename"], timeout=60) as response, temporary.open("wb") as output:
                while block := response.read(1024 * 1024):
                    digest.update(block)
                    output.write(block)
            if digest.hexdigest() != expected:
                raise RuntimeError(f"パッケージのSHA256が一致しません：{package}")
            temporary.replace(archive)
        subprocess.run(["dpkg-deb", "--extract", str(archive), str(DESTINATION)],
                       check=True, timeout=60)
        installed.append({"package": package, "version": fields["Version"],
                          "sha256": expected, "source": MIRROR + fields["Filename"]})
        print(f"展開済み：{package}", flush=True)
    (DESTINATION / "packages.json").write_text(
        json.dumps(installed, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    dictionaries = list(DESTINATION.rglob("sys.dic"))
    voices = list(DESTINATION.rglob("*.htsvoice"))
    if not dictionaries or not voices:
        raise RuntimeError("辞書または音声モデルの展開を確認できません。")
    print(f"辞書：{dictionaries[0].parent}", flush=True)
    print(f"音声：{voices[0]}", flush=True)


if __name__ == "__main__":
    prepare()

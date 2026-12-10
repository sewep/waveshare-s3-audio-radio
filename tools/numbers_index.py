"""Lista paczek nagrań liczebników do pobrania przez radio (numbers.tsv w wydaniu).

Radio czyta numbers.tsv z najnowszego wydania (releases/latest/download/numbers.tsv) i pokazuje
z niej języki zapowiedzi numeru stacji do pobrania na FFat. Komplet wkompilowany (domyślny język)
działa bez tej listy; pozostałe języki radio dociąga jako paczki opisane tutaj.

Format wiersza (tabulatory): lang, format, rozmiar, sha256, adres numbers-<lang>.bin.

Paczki (firmware/numbers/numbers-<lang>.bin) powstają lokalnie generatorem (tools/gen_station_numbers.py)
i są zakomitowane w repo — CI nie ma modelu głosu Pipera. Ten skrypt je tylko opisuje.

Użycie (GitHub Actions; lokalnie działa bez sieci):
    python tools/numbers_index.py --repo sewep/waveshare-s3-audio-radio --tag v1.5.0 \\
        --dir firmware/numbers --out dist/numbers.tsv
"""

import argparse
import glob
import hashlib
import os
import re
import struct
import sys

try:  # polskie znaki w komunikatach działają też na konsoli Windows (cp1252)
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

PACK_MAGIC = b"SNP1"
NAME_RE = re.compile(r"numbers-([a-z]{2}(?:-[A-Za-z]+)?)\.bin$")


def pack_format(path: str) -> int:
    with open(path, "rb") as f:
        head = f.read(6)
    if len(head) < 6 or head[:4] != PACK_MAGIC:
        raise ValueError(f"{path}: to nie jest paczka SNP")
    return struct.unpack("<H", head[4:6])[0]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--tag", required=True)
    ap.add_argument("--dir", required=True, help="katalog z paczkami numbers-<lang>.bin")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    base = f"https://github.com/{args.repo}/releases/download/{args.tag}/"
    lines = []
    for path in sorted(glob.glob(os.path.join(args.dir, "numbers-*.bin"))):
        m = NAME_RE.search(os.path.basename(path))
        if not m:
            print(f"pomijam {path}: nazwa nie pasuje do numbers-<lang>.bin", file=sys.stderr)
            continue
        lang = m.group(1)
        data = open(path, "rb").read()
        sha = hashlib.sha256(data).hexdigest()
        lines.append(f"{lang}\t{pack_format(path)}\t{len(data)}\t{sha}\t{base}{os.path.basename(path)}")
        print(f"{lang}: {len(data)} B, {sha[:12]}…")

    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    with open(args.out, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + ("\n" if lines else ""))
    print(f"zapisano {args.out}, {len(lines)} języków")
    return 0


if __name__ == "__main__":
    sys.exit(main())

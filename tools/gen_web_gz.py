"""Skompresowane teksty strony dla radia: radio/web_gz.h (nie edytuj go ręcznie).

Strona (radio/web_page.h), słowniki tłumaczeń (radio/i18n_<kod>.h) i tabela stref czasowych
(radio/timezones.h) zostają źródłem do edycji, ale do programu trafiają spakowane gzipem: radio
wysyła je przeglądarce tak, jak są (Content-Encoding: gzip), a klientowi bez gzip rozpakowuje
je w locie funkcją z ROM układu (radio/webgz.cpp). Program jest przez to mniejszy o ok. 88 KB.

Po każdej zmianie źródła:
    python tools/gen_web_gz.py            zapisuje radio/web_gz.h
    python tools/gen_web_gz.py --check    sprawdza, czy radio/web_gz.h odpowiada źródłom (CI)

Plik jest powtarzalny: gzip bez nazwy pliku i z czasem 0. --check porównuje treść po
rozpakowaniu, więc inna wersja zlib (inne bajty, ta sama treść) nie jest błędem.
"""

import argparse
import ast
import gzip
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RADIO = ROOT / "radio"
OUT = RADIO / "web_gz.h"


def raw_string(path: Path, name: str) -> bytes:
    """Treść R"TAG(...)TAG" przypisana do zmiennej name."""
    text = path.read_text(encoding="utf-8")
    m = re.search(r"\b" + re.escape(name) + r'\[\]\s*PROGMEM\s*=\s*R"(\w*)\(', text)
    if not m:
        sys.exit(f"{path.name}: nie ma {name}")
    end = text.find(")" + m.group(1) + '"', m.end())
    if end < 0:
        sys.exit(f"{path.name}: {name} bez końca napisu")
    return text[m.end():end].encode("utf-8")


def string_literals(path: Path, name: str) -> bytes:
    """Treść zmiennej złożonej ze zwykłych napisów C ("..." "..." ...;)."""
    text = path.read_text(encoding="utf-8")
    m = re.search(r"\b" + re.escape(name) + r"\[\]\s*PROGMEM\s*=", text)
    if not m:
        sys.exit(f"{path.name}: nie ma {name}")
    body = text[m.end():text.index(";", m.end())]
    return "".join(ast.literal_eval(s) for s in re.findall(r'"(?:[^"\\]|\\.)*"', body)).encode("utf-8")


def sources() -> list[tuple[str, bytes]]:
    assets = [("INDEX_HTML", raw_string(RADIO / "web_page.h", "INDEX_HTML"))]
    for f in sorted(RADIO.glob("i18n_*.h")):
        var = "I18N_" + f.stem[len("i18n_"):].upper()
        assets.append((var, raw_string(f, var)))
    assets.append(("TIMEZONES", string_literals(RADIO / "timezones.h", "TIMEZONES")))
    return assets


def render(assets: list[tuple[str, bytes]]) -> str:
    out = [
        "// Wygenerowane przez tools/gen_web_gz.py z web_page.h, i18n_*.h i timezones.h; nie edytuj ręcznie.",
        "#pragma once",
        '#include "webgz.h"',
        "",
    ]
    for name, data in assets:
        gz = gzip.compress(data, compresslevel=9, mtime=0)
        out.append(f"// {name}: {len(data)} B, spakowane {len(gz)} B")
        out.append(f"static const uint8_t {name}_GZ[] = {{")
        for i in range(0, len(gz), 20):
            out.append("    " + ",".join(str(b) for b in gz[i:i + 20]) + ",")
        out.append("};")
        out.append(f"static const webgz::Asset {name} = {{{name}_GZ, sizeof({name}_GZ), {len(data)}}};")
        out.append("")
    return "\n".join(out)


def committed(text: str) -> dict[str, bytes]:
    found = {}
    for name, body in re.findall(r"static const uint8_t (\w+)_GZ\[\] = \{(.*?)\};", text, re.S):
        found[name] = gzip.decompress(bytes(int(b) for b in re.findall(r"\d+", body)))
    return found


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--check", action="store_true", help="tylko sprawdź radio/web_gz.h")
    args = ap.parse_args()
    assets = sources()
    text = render(assets)
    if not args.check:
        OUT.write_text(text, encoding="utf-8", newline="\n")
        for name, data in assets:
            print(f"{name}: {len(data)} B -> {len(gzip.compress(data, 9, mtime=0))} B")
        return 0
    if not OUT.exists():
        print("Brak radio/web_gz.h: uruchom python tools/gen_web_gz.py", file=sys.stderr)
        return 1
    have = committed(OUT.read_text(encoding="utf-8"))
    bad = [n for n, d in assets if have.get(n) != d] + [n for n in have if n not in dict(assets)]
    if bad:
        print(f"radio/web_gz.h nie odpowiada źródłom ({', '.join(bad)}): uruchom python tools/gen_web_gz.py",
              file=sys.stderr)
        return 1
    print("radio/web_gz.h zgodny ze źródłami")
    return 0


if __name__ == "__main__":
    sys.exit(main())

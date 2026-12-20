"""Generuje nagranie „zero” w kilku językach do radio/number_zero.h (wkompilowane w firmware).

Radio wypowiada po konfiguracji przez Bluetooth ostatnią liczbę swojego adresu IP cyfra po cyfrze
(radio/bleprov.cpp, numbers::digitPath). Cyfry 1..9 to zwykłe nagrania numerów stacji, zera w nich
nie ma. Ten sam głos i to samo kodowanie co tools/gen_station_numbers.py:

    python tools/gen_number_zero.py en=en_US-lessac-medium.onnx pl=pl_PL-gosia-medium.onnx
"""

import sys

from piper import PiperVoice

from gen_station_numbers import OUT_RATE, c_array, encode_mp3, prepare, synthesize

ZERO = {"en": "zero", "pl": "zero"}
OUT = "radio/number_zero.h"


def main() -> None:
    langs = []
    for arg in sys.argv[1:]:
        lang, model = arg.split("=", 1)
        audio, rate = synthesize(PiperVoice.load(model), ZERO[lang])
        clip = encode_mp3(prepare(audio, rate))
        langs.append((lang, clip))
        print(f"{lang}: {len(clip)} B")
    parts = [
        "#pragma once\n",
        "// Wygenerowane przez tools/gen_number_zero.py — nie edytuj ręcznie.\n",
        f"// „Zero” (Piper, MP3 {OUT_RATE // 1000} kHz mono), do wypowiadania adresu IP.\n\n",
        "#include <stdint.h>\n#include <stddef.h>\n\n",
    ]
    parts += [c_array(f"NUMBER_ZERO_{lang.upper()}", clip) + "\n" for lang, clip in langs]
    parts.append("struct ZeroClip {\n  const char* lang;\n  const uint8_t* data;\n  size_t len;\n};\n\n")
    parts.append("static const ZeroClip NUMBER_ZERO_CLIPS[] = {\n")
    parts += [f'  {{"{lang}", NUMBER_ZERO_{lang.upper()}, sizeof(NUMBER_ZERO_{lang.upper()})}},\n' for lang, _ in langs]
    parts.append("};\n")
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        f.write("".join(parts))
    print(f"zapisano {OUT}")


if __name__ == "__main__":
    main()

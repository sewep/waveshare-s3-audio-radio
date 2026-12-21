"""Generuje nagrania „zero” do radio/clips/zero-<lang>.mp3.

Radio wypowiada po konfiguracji przez Bluetooth ostatnią liczbę swojego adresu IP cyfra po cyfrze
(numbers::writeDigits). Cyfry 1..9 to zwykłe nagrania numerów stacji, zera w nich nie ma. Te pliki
wkleja do programu build ESP-IDF (EMBED_FILES w idf/main/CMakeLists.txt). Ten sam głos i to samo
kodowanie co tools/gen_station_numbers.py:

    python tools/gen_number_zero.py en=en_US-lessac-medium.onnx pl=pl_PL-gosia-medium.onnx
"""

import sys

from piper import PiperVoice

from gen_station_numbers import encode_mp3, prepare, synthesize

ZERO = {"en": "zero", "pl": "zero"}


def main() -> None:
    for arg in sys.argv[1:]:
        lang, model = arg.split("=", 1)
        audio, rate = synthesize(PiperVoice.load(model), ZERO[lang])
        path = f"radio/clips/zero-{lang}.mp3"
        with open(path, "wb") as f:
            f.write(encode_mp3(prepare(audio, rate)))
        print(f"zapisano {path}")


if __name__ == "__main__":
    main()

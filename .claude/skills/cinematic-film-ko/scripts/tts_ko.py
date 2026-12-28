#!/usr/bin/env python3
"""Record every take in script.json with a free Korean voice that runs on this computer (Supertonic 3, MIT).

  pip install sherpa-onnx
  python3 tts_ko.py --project my-film                      # voice 6, a low male voice
  python3 tts_ko.py --project my-film --voice 0 --speed 1.05 --only T02
  python3 tts_ko.py --project my-film --samples            # one short WAV per voice, to choose by ear

The first run downloads the model (about 130 MB) to ~/.cache/cinematic-film. Voices 0 to 4 are
female, 5 to 9 are male. No account, key or per-use cost.

Lines are spoken one at a time and joined with a fixed pause, so split_takes.py always finds the
boundaries. The same voice style is used for every line, which keeps the delivery even.
Writes audio/takes/<take>.wav. Then run split_takes.py and build_narration.py as usual.
"""
import argparse
import json
import pathlib
import sys
import tarfile
import urllib.request
import wave

import numpy as np

MODEL = "sherpa-onnx-supertonic-3-tts-int8-2026-05-11"
URL = f"https://github.com/k2-fsa/sherpa-onnx/releases/download/tts-models/{MODEL}.tar.bz2"
SAMPLE = "안녕하세요. 이 목소리로 다큐멘터리를 읽어 드리겠습니다."


def model_dir(cache):
    d = cache / MODEL
    if (d / "voice.bin").exists():
        return d
    cache.mkdir(parents=True, exist_ok=True)
    arc = cache / f"{MODEL}.tar.bz2"
    print(f"downloading the Korean voice (about 130 MB) to {cache}")
    part = arc.with_suffix(".part")
    urllib.request.urlretrieve(URL, part); part.replace(arc)
    with tarfile.open(arc) as t:
        t.extractall(cache, filter="data") if hasattr(tarfile, "data_filter") else t.extractall(cache)
    arc.unlink()
    return d


def load(d, threads):
    try:
        import sherpa_onnx as so
    except ImportError:
        sys.exit("missing package: pip install sherpa-onnx")
    f = lambda n: str(d / n)
    cfg = so.OfflineTtsConfig(model=so.OfflineTtsModelConfig(num_threads=threads, supertonic=so.OfflineTtsSupertonicModelConfig(
        duration_predictor=f("duration_predictor.int8.onnx"), text_encoder=f("text_encoder.int8.onnx"),
        vector_estimator=f("vector_estimator.int8.onnx"), vocoder=f("vocoder.int8.onnx"),
        tts_json=f("tts.json"), unicode_indexer=f("unicode_indexer.bin"), voice_style=f("voice.bin"))))
    tts = so.OfflineTts(cfg)

    def say(text, voice, speed):
        g = so.GenerationConfig()
        g.sid, g.num_steps, g.speed, g.extra = voice, 16, speed, {"lang": "ko"}
        a = tts.generate(text, g)
        return trim(np.asarray(a.samples, np.float32), a.sample_rate), a.sample_rate
    return say


def trim(x, sr):
    """Cut the silence the model pads each line with, leaving 30 ms so soft consonants survive."""
    loud = np.flatnonzero(np.abs(x) > 0.01)
    if not len(loud):
        return x
    pad = int(0.03 * sr)
    return x[max(0, loud[0] - pad):loud[-1] + pad]


def save(path, x, sr):
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--project", required=True)
    ap.add_argument("--voice", type=int, default=6, choices=range(10), help="0-4 female, 5-9 male")
    ap.add_argument("--speed", type=float, default=0.93, help="1.0 is brisk; 0.93 suits a documentary")
    ap.add_argument("--pause", type=int, default=800, help="pause between lines, ms (split_takes.py cuts there)")
    ap.add_argument("--only", default="", help="comma-separated take names to (re)record")
    ap.add_argument("--samples", action="store_true", help="write audio/samples/voice_N.wav for all ten voices")
    ap.add_argument("--threads", type=int, default=4)
    ap.add_argument("--cache", default=str(pathlib.Path.home() / ".cache" / "cinematic-film"))
    a = ap.parse_args()
    proj = pathlib.Path(a.project)
    say = load(model_dir(pathlib.Path(a.cache)), a.threads)
    if a.samples:
        d = proj / "audio" / "samples"; d.mkdir(parents=True, exist_ok=True)
        for v in range(10):
            save(d / f"voice_{v}.wav", *say(SAMPLE, v, a.speed))
        print(f"ten voices -> {d}"); return
    script = json.loads((proj / "script.json").read_text(encoding="utf-8"))
    tdir = proj / "audio" / "takes"; tdir.mkdir(parents=True, exist_ok=True)
    only = {x.strip() for x in a.only.split(",") if x.strip()}
    for take in script["takes"]:
        if only and take["take"] not in only:
            continue
        parts = []
        for i, line in enumerate(take["lines"]):
            x, sr = say(line["spoken"], a.voice, a.speed)
            if i:
                parts.append(np.zeros(int(sr * a.pause / 1000), np.float32))
            parts.append(x)
        x = np.concatenate(parts)
        save(tdir / f"{take['take']}.wav", x, sr)
        print(f"{take['take']:<20} {len(take['lines'])} lines {len(x) / sr:5.1f}s")


if __name__ == "__main__":
    main()

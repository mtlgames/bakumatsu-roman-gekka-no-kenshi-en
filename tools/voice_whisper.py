"""Transcribe .wav files with faster-whisper (Japanese), VAD off, word timings on.

  work/voice/venv/Scripts/python -X utf8 tools/voice_whisper.py OUT.tsv WAV... [--model large-v3] [--prompt TEXT]

Needs the venv: python -m venv work/voice/venv; pip install faster-whisper nvidia-cublas-cu12 nvidia-cudnn-cu12
One row per segment: file, start s, end s, no-speech probability, average log probability, text.
"""
import argparse
import glob
import os
import site
import subprocess
from pathlib import Path

import numpy as np

for sp in site.getsitepackages():  # CUDA DLLs from the nvidia wheels
    for d in glob.glob(os.path.join(sp, "nvidia", "*", "bin")):
        os.add_dll_directory(d)
        os.environ["PATH"] = d + os.pathsep + os.environ["PATH"]

from faster_whisper import WhisperModel  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("out", type=Path)
    ap.add_argument("wav", nargs="+")
    ap.add_argument("--model", default="large-v3")
    ap.add_argument("--prompt", default=None)
    ap.add_argument("--fast", action="store_true", help="one try per window (music tracks take minutes otherwise)")
    ap.add_argument("--words", action="store_true", help="one row per word instead of per segment")
    a = ap.parse_args()
    paths = [Path(p) for w in a.wav for p in (sorted(glob.glob(w)) or [w])]
    model = WhisperModel(a.model, device="cuda", compute_type="float16")
    rows = ["file\tstart\tend\tno_speech\tlogprob\ttext"]
    for p in paths:
        # ffmpeg, not faster-whisper's own loader: that one breaks on current PyAV (metadata_errors).
        pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", str(p), "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
                             capture_output=True, check=True).stdout
        segs, _ = model.transcribe(np.frombuffer(pcm, np.float32),language="ja", beam_size=5, vad_filter=False, word_timestamps=True,
                                   condition_on_previous_text=False, initial_prompt=a.prompt,
                                   temperature=0 if a.fast else [0, 0.2, 0.4, 0.6, 0.8, 1])
        n = 0
        for s in segs:
            n += 1
            if a.words:
                rows += [f"{p.stem}\t{w.start:.2f}\t{w.end:.2f}\t\t{w.probability:.2f}\t{w.word}" for w in s.words]
            else:
                rows.append(f"{p.stem}\t{s.start:.2f}\t{s.end:.2f}\t{s.no_speech_prob:.2f}\t{s.avg_logprob:.2f}\t"
                            + s.text.strip())
        print(f"{p.stem}: {n} segments", flush=True)
        a.out.write_text("\n".join(rows) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()

"""Render game playback assets from unmodified PCM sources. Requires NumPy.
Run python Tools/Noel/master_sfx.py after replacing any original cue.
No decoder, resampling, latency or extra per-frame DSP on the headset.
"""
from pathlib import Path
import hashlib
import json
import wave
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
ORIGINAL = ROOT / "app/src/main/res/raw"
OUT = ROOT / "app/src/audible/res/raw"
LOOPS = {"noel_idlejet", "noel_crank"}
# Short-window programme level. Keep sustained beds below action cues.
TARGETS = {"noel_idlejet": -16.8, "noel_crank": -16.5,
           "noel_detent": -15.5, "noel_bellhit": -15.0,
           "noel_coast": -15.2, "jb_boom": -13.0, "jb_lift": -13.5}
CEILING = 10**(-2.5 / 20)

def db(x):
    return float(20 * np.log10(max(1e-9, x)))

def rms(x):
    return db(np.sqrt(np.mean(x*x)))

def level(x):
    # 90th percentile of 50 ms windows discounts designed silence and tails.
    blocks = x[:len(x)//2400*2400].reshape(-1, 2400)
    return db(np.percentile(np.sqrt((blocks*blocks).mean(axis=1)), 90))

def limited(x, boost, loop):
    # Limit in 1 ms blocks. A ramp on each side of a block is bounded
    # by that block's gain. Apply lookahead and release in the gain domain.
    y = x * 10**(boost / 20)
    if loop:
        y = np.tile(y, 3)
    n = len(y)
    peaks = np.max(np.abs(np.pad(y, (0, -n % 48)).reshape(-1, 48)), axis=1)
    gain = np.minimum(1., CEILING / np.maximum(peaks, 1e-9))
    for i in range(len(gain)-2, -1, -1):
        gain[i] = min(gain[i], gain[i+1] + .11)
    for i in range(1, len(gain)):
        gain[i] = min(gain[i], gain[i-1] + .023)
    ends = np.minimum(np.r_[gain[0], gain], np.r_[gain, gain[-1]])
    y *= np.interp(np.arange(n), np.arange(len(ends))*48, ends)
    return y[len(x):2*len(x)] if loop else y

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def render(p):
    with wave.open(str(p), "rb") as reader:
        assert (reader.getframerate(),reader.getnchannels(),reader.getsampwidth()) == (48000,1,2)
        data = reader.readframes(reader.getnframes())
    x = np.frombuffer(data, dtype="<i2").astype(np.float64) / 32768
    target = TARGETS.get(p.stem, -13.0)
    before = level(x)
    boost = np.clip(target-before, 0., 16.)
    for _ in range(4):
        y = limited(x, boost, p.stem in LOOPS)
        error = target - level(y)
        if error < .15 or boost >= 16:
            break
        boost = min(16., boost + min(3.,error))
    assert len(x) == len(y) and np.max(np.abs(y)) <= CEILING + 1e-8
    pcm = np.rint(y*32768).astype("<i2")
    out = OUT / p.name
    with wave.open(str(out), "wb") as writer:
        writer.setparams((1,2,48000,len(pcm),"NONE","not compressed"))
        writer.writeframes(pcm.tobytes())
    return dict(source=sha(p), master=sha(out), frames=len(x),
                before=round(rms(x),2), after=round(rms(y),2),
                boost_db=round(rms(y)-rms(x),2), peak_db=round(db(max(abs(y))),2))

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    report = {p.name:render(p) for p in sorted(ORIGINAL.glob("*.wav"))}
    assert set(report) == {p.name for p in OUT.glob("*.wav")}
    (OUT.parents[1]/"masters.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    print("Mastered",len(report),"cues. Median RMS gain",np.median([a["boost_db"] for a in report.values()]),"dB")

if __name__ == "__main__":
    main()

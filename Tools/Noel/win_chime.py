"""Synthesize the three rising chimes and the resolving chord for a full Noel key."""
from pathlib import Path
import math
import wave
import numpy as np

root = Path(__file__).resolve().parents[2]
rate = 48000
samples = np.arange(round(1.32 * rate)) / rate
audio = np.zeros((len(samples), 2))

def bell(at, midi, volume, pan, decay):
    t = np.maximum(samples - at, 0)
    f = 440 * 2 ** ((midi - 69) / 12)
    signal = np.zeros_like(t)
    for ratio, k, dur in [(1, .79, 1), (1.002, .19, .92), (2.001, .34, .7),
                          (3.012, .15, .32), (4.13, .13, .24), (5.37, .07, .16)]:
        signal += k * np.sin(math.tau*f*ratio*t) * np.exp(-t/(dur*decay))
    signal *= (1-np.exp(-1000*t))*volume
    audio[:] += signal[:,None] * np.sqrt([1-pan,1+pan])

# The shimmer follows the left, centre and right star, then a soft tonic.
for i, note in enumerate((76, 79, 83)):
    bell(i*.092, note, .55+.05*i, (i-1)*.29, .13)
    bell(i*.092+.008, note-12, .27, (i-1)*.16, .083)
for note,vol,p in [(60,.25,-.22),(67,.24,.23),(76,.21,-.21),(84,.60,.09),(91,.14,.33)]:
    bell(.290, note, vol, p, .238)
for i,note in enumerate((88,91,96)):
    bell(.395+i*.049, note, .093, .30-i*.33, .109)
dry = audio.copy()
for offset, gain in [(.036,.078),(.081,.086),(.131,.06),(.216,.038)]:
    j = round(offset*rate)
    audio[j:] += dry[:-j,::-1]*gain
audio[-7200:] *= np.linspace(1,0,7200)[:,None]
audio = np.tanh(audio*.89)
pcm = (audio * (23400 / np.abs(audio).max())).astype('<i2').tobytes()
# Historical preview only. import_jimeng.py supplies the live mechanical cue.
for f in ['output/NoelSelector/LegacyWin.wav']:
    with wave.open(str(root/f),'wb') as out:
        out.setparams((2,2,rate,len(samples),'NONE',''))
        out.writeframes(pcm)

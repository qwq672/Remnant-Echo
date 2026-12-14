#!/usr/bin/env python3
"""
用户澄清：上下两行是同一旋律的两个变体（变体A/变体B），不是连续段。
重新生成清晰的对比版本。

变体A: C5 B4 G4 D4/C4 C4 D4 C4 G4
变体B: C5 B4 G4 D4/C4 D4 E4 D4 G4
"""
import numpy as np
import soundfile as sf

NOTE_FREQ = {
    'C4': 261.63, 'D4': 293.66, 'E4': 329.63, 'F4': 349.23,
    'G4': 392.00, 'A4': 440.00, 'B4': 493.88,
    'C5': 523.25, 'D5': 587.33, 'E5': 659.25,
    'C3': 130.81, 'G3': 196.00, 'E3': 164.81,
}

SR = 22050

def synth_note(freq, dur_sec, vol=0.32, decay=5.0):
    """柔和钢琴音色"""
    t = np.linspace(0, dur_sec, int(SR*dur_sec), endpoint=False)
    env = np.exp(-t * decay)
    wave = (
        np.sin(2*np.pi*freq*t) * 1.0 +
        np.sin(2*np.pi*freq*2*t) * 0.22 +
        np.sin(2*np.pi*freq*3*t) * 0.07
    ) * env * vol
    return wave

def synth_chord(freqs, dur_sec, vol=0.20, decay=3.5):
    """和弦（多音同时）"""
    t = np.linspace(0, dur_sec, int(SR*dur_sec), endpoint=False)
    env = np.exp(-t * decay)
    wave = np.zeros_like(t)
    for f in freqs:
        wave += np.sin(2*np.pi*f*t) * 1.0 + np.sin(2*np.pi*f*2*t) * 0.18
    return wave * env * vol / len(freqs)

beat = 0.45  # 略快一点，135bpm

# 两个变体的旋律（D4/C4 解读为同时和弦——和声更"先民遗产"感）
variant_a = [
    ('C5', 1), ('B4', 1), ('G4', 1),
    ('D4/C4', 1),
    ('C4', 1), ('D4', 1), ('C4', 1), ('G4', 2),
]

variant_b = [
    ('C5', 1), ('B4', 1), ('G4', 1),
    ('D4/C4', 1),
    ('D4', 1), ('E4', 1), ('D4', 1), ('G4', 2),
]

def render(melody, label, decay=4.5):
    out = []
    # 开头 0.3 秒静音作为标识
    out.append(np.zeros(int(SR * 0.3)))
    for note, beats in melody:
        dur = beat * beats
        if '/' in note:
            freqs = [NOTE_FREQ[n] for n in note.split('/')]
            out.append(synth_chord(freqs, dur, decay=decay))
        else:
            freq = NOTE_FREQ[note]
            out.append(synth_note(freq, dur, decay=decay))
        out.append(np.zeros(int(SR * 0.02)))  # 衔接
    audio = np.concatenate(out)
    # 底层 pad（C 大调持续低音 C3+G3）
    t = np.linspace(0, len(audio)/SR, len(audio), endpoint=False)
    pad = (
        np.sin(2*np.pi*NOTE_FREQ['C3']*t) * 0.05 +
        np.sin(2*np.pi*NOTE_FREQ['G3']*t) * 0.04
    ) * np.exp(-t * 0.4)
    audio = audio + pad
    audio = audio / np.max(np.abs(audio)) * 0.7
    return audio.astype(np.float32)

# 渲染两个变体
audio_a = render(variant_a, "A", decay=4.5)  # 变体A：更深沉
audio_b = render(variant_b, "B", decay=5.5)  # 变体B：稍亮

# 中间留 1.5 秒静音
silence = np.zeros(int(SR * 1.5), dtype=np.float32)

# 末尾 fade out
def add_fade(audio, fade_sec=1.0):
    fade_len = int(SR * fade_sec)
    if len(audio) > fade_len:
        fade = np.linspace(1, 0, fade_len)
        audio[-fade_len:] *= fade
    return audio

audio_a = add_fade(audio_a)
audio_b = add_fade(audio_b)

final = np.concatenate([audio_a, silence, audio_b])
# 整体末尾再加 fade
final = add_fade(final, fade_sec=1.5)

sf.write('/home/z/my-project/download/melody_variants.wav', final, SR)
print(f"Wrote melody_variants.wav")
print(f"  Variant A: 0.00 - {len(audio_a)/SR:.2f}s (C4 D4 C4 G4 — 收敛, 主音围绕)")
print(f"  Silence:   {len(audio_a)/SR:.2f}s - {len(audio_a)/SR + 1.5:.2f}s")
print(f"  Variant B: {len(audio_a)/SR + 1.5:.2f}s - end (D4 E4 D4 G4 — 开放, II-III-II 围绕)")
print(f"  Total:     {len(final)/SR:.2f}s")

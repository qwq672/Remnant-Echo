#!/usr/bin/env python3
"""
完整旋律对比：
- 前段变体 A 单独（重复）
- 前段变体 B 单独（重复）
- 前段变体 A + 后段（A-B 完整）
- 前段变体 B + 后段（A-B 完整）
- 前段变体 B + 后段 + 主音 C4 解决（玩家完成版）

后段：C5 B4 G4 D4/C4 D4/C4 E4 C5 D5/B4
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

def kalimba(freq, dur, vol=0.32):
    """卡林巴：木质共鸣+短衰减+轻微颤音（先民遗物感）"""
    t = np.linspace(0, dur, int(SR*dur), endpoint=False)
    env = np.exp(-t * 4.0)
    vibrato = 1 + 0.005 * np.sin(2*np.pi*5*t)
    wave = (
        np.sin(2*np.pi*freq*t*vibrato) * 1.0 +
        np.sin(2*np.pi*freq*2*t) * 0.35 +
        np.sin(2*np.pi*freq*4*t) * 0.15
    ) * env * vol
    return wave

def synth_chord(freqs, dur, vol=0.18):
    """和弦"""
    t = np.linspace(0, dur, int(SR*dur), endpoint=False)
    env = np.exp(-t * 3.5)
    wave = np.zeros_like(t)
    for f in freqs:
        wave += np.sin(2*np.pi*f*t) * 1.0 + np.sin(2*np.pi*f*2*t) * 0.30
    return wave * env * vol / len(freqs)

beat = 0.45

# 前段变体 A
variant_a = [
    ('C5', 1), ('B4', 1), ('G4', 1),
    ('D4/C4', 1),
    ('C4', 1), ('D4', 1), ('C4', 1), ('G4', 2),
]

# 前段变体 B
variant_b = [
    ('C5', 1), ('B4', 1), ('G4', 1),
    ('D4/C4', 1),
    ('D4', 1), ('E4', 1), ('D4', 1), ('G4', 2),
]

# 后段
post_section = [
    ('C5', 1), ('B4', 1), ('G4', 1),
    ('D4/C4', 1), ('D4/C4', 1),
    ('E4', 1), ('C5', 1),
    ('D5/B4', 2),
]

# 玩家完成版（接续主音 C4 解决）
completion = [
    ('C4', 4),  # 长主音解决
]

def render_section(section, gap_after=0.05):
    out = []
    for note, beats in section:
        dur = beat * beats
        if '/' in note:
            freqs = [NOTE_FREQ[n] for n in note.split('/')]
            out.append(synth_chord(freqs, dur))
        else:
            freq = NOTE_FREQ[note]
            out.append(kalimba(freq, dur))
        out.append(np.zeros(int(SR * gap_after)))
    return np.concatenate(out)

def add_pad(audio, key='C'):
    """加底层 pad"""
    t = np.linspace(0, len(audio)/SR, len(audio), endpoint=False)
    if key == 'C':
        pad = (
            np.sin(2*np.pi*NOTE_FREQ['C3']*t) * 0.05 +
            np.sin(2*np.pi*NOTE_FREQ['G3']*t) * 0.04
        )
    elif key == 'A':
        pad = (
            np.sin(2*np.pi*NOTE_FREQ['A4']/2*t) * 0.05 +
            np.sin(2*np.pi*NOTE_FREQ['E3']*t) * 0.04
        )
    pad *= np.exp(-t * 0.3)
    return audio + pad

def normalize_fade(audio, fade_sec=0.8):
    audio = audio / np.max(np.abs(audio)) * 0.7
    fade_len = int(SR * fade_sec)
    if len(audio) > fade_len:
        audio[-fade_len:] *= np.linspace(1, 0, fade_len)
    return audio.astype(np.float32)

# 渲染 5 个版本
versions = []

# 1. 前段变体 A 单独（重复一次）
a_repeat = np.concatenate([render_section(variant_a), np.zeros(int(SR*0.15)), render_section(variant_a)])
versions.append(('1. 前段变体 A ×2 (重复)', normalize_fade(add_pad(a_repeat))))

# 2. 前段变体 B 单独（重复一次）
b_repeat = np.concatenate([render_section(variant_b), np.zeros(int(SR*0.15)), render_section(variant_b)])
versions.append(('2. 前段变体 B ×2 (重复)', normalize_fade(add_pad(b_repeat))))

# 3. 前段变体 A + 后段（A-B 完整）
ab_a = np.concatenate([render_section(variant_a), np.zeros(int(SR*0.15)), render_section(post_section)])
versions.append(('3. 变体 A + 后段 (A-B 完整)', normalize_fade(add_pad(ab_a))))

# 4. 前段变体 B + 后段（A-B 完整）
ab_b = np.concatenate([render_section(variant_b), np.zeros(int(SR*0.15)), render_section(post_section)])
versions.append(('4. 变体 B + 后段 (A-B 完整)', normalize_fade(add_pad(ab_b))))

# 5. 前段变体 B + 后段 + 主音 C4 解决（玩家完成版）
ab_complete = np.concatenate([
    render_section(variant_b), np.zeros(int(SR*0.15)),
    render_section(post_section), np.zeros(int(SR*0.1)),
    render_section(completion)
])
versions.append(('5. 变体 B + 后段 + C4 解决 (玩家完成版)', normalize_fade(add_pad(ab_complete), fade_sec=1.5)))

# 拼接所有版本，每个之间留 1.5 秒静音
silence = np.zeros(int(SR * 1.5), dtype=np.float32)
parts = []
for i, (name, audio) in enumerate(versions):
    parts.append(audio)
    if i < len(versions) - 1:
        parts.append(silence)

final = np.concatenate(parts)
sf.write('/home/z/my-project/download/melody_full_structure.wav', final, SR)

print(f"Wrote melody_full_structure.wav")
print(f"Total: {len(final)/SR:.2f}s")
print(f"\n时间索引：")
t = 0
for name, audio in versions:
    print(f"  {t:6.2f}s - {t + len(audio)/SR:6.2f}s : {name}")
    t += len(audio)/SR + 1.5

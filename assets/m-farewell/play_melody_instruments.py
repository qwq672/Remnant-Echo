#!/usr/bin/env python3
"""
为用户的旋律生成多种乐器候选版本，帮助用户找出"脑海中"的音色。
统一使用变体 B (D4 E4 D4 G4 结尾)。

候选乐器：
1. Music Box (音乐盒)
2. Kalimba (卡林巴/拇指琴)
3. Harp (竖琴)
4. Synth Pad (合成器 Pad, C418 风格)
5. Dulcimer (扬琴)
6. Harpsichord (大键琴)
7. Marimba (木琴/音符盒感)
8. Glass Harmonica (玻璃琴)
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

# ===== 乐器音色合成 =====

def music_box(freq, dur, vol=0.3):
    """音乐盒：高频金属共鸣+快速衰减"""
    t = np.linspace(0, dur, int(SR*dur), endpoint=False)
    env = np.exp(-t * 8.0)
    wave = (
        np.sin(2*np.pi*freq*t) * 1.0 +
        np.sin(2*np.pi*freq*3*t) * 0.6 +
        np.sin(2*np.pi*freq*5.4*t) * 0.3 +
        np.sin(2*np.pi*freq*8.2*t) * 0.15
    ) * env * vol
    return wave

def kalimba(freq, dur, vol=0.35):
    """卡林巴/拇指琴：木质共鸣+短衰减+轻微颤音"""
    t = np.linspace(0, dur, int(SR*dur), endpoint=False)
    env = np.exp(-t * 4.5)
    vibrato = 1 + 0.005 * np.sin(2*np.pi*5*t)
    wave = (
        np.sin(2*np.pi*freq*t*vibrato) * 1.0 +
        np.sin(2*np.pi*freq*2*t) * 0.35 +
        np.sin(2*np.pi*freq*4*t) * 0.15
    ) * env * vol
    return wave

def harp(freq, dur, vol=0.28):
    """竖琴：弦拨+长衰减+多谐波"""
    t = np.linspace(0, dur, int(SR*dur), endpoint=False)
    attack = np.minimum(t / 0.005, 1.0)
    env = attack * np.exp(-t * 2.0)
    wave = (
        np.sin(2*np.pi*freq*t) * 1.0 +
        np.sin(2*np.pi*freq*2*t) * 0.4 +
        np.sin(2*np.pi*freq*3*t) * 0.25 +
        np.sin(2*np.pi*freq*4.7*t) * 0.12
    ) * env * vol
    return wave

def synth_pad(freq, dur, vol=0.22):
    """合成器 Pad：缓慢 attack+长延音+滤波感（C418 风格）"""
    t = np.linspace(0, dur, int(SR*dur), endpoint=False)
    attack = np.minimum(t / 0.15, 1.0)
    release = np.minimum((dur - t) / 0.3, 1.0)
    env = attack * release
    # 多个失谐振荡器叠加
    detunes = [-7, -3, 0, 4, 7]  # cents
    wave = np.zeros_like(t)
    for d in detunes:
        f = freq * 2**(d/1200)
        wave += np.sin(2*np.pi*f*t)
    wave /= len(detunes)
    # 加入轻微颤音
    wave *= 1 + 0.008 * np.sin(2*np.pi*4.5*t)
    return wave * env * vol

def dulcimer(freq, dur, vol=0.30):
    """扬琴：击弦+短衰减+多谐波"""
    t = np.linspace(0, dur, int(SR*dur), endpoint=False)
    env = np.exp(-t * 5.5)
    wave = (
        np.sin(2*np.pi*freq*t) * 1.0 +
        np.sin(2*np.pi*freq*2*t) * 0.5 +
        np.sin(2*np.pi*freq*3.8*t) * 0.25 +
        np.sin(2*np.pi*freq*5.9*t) * 0.12
    ) * env * vol
    return wave

def harpsichord(freq, dur, vol=0.28):
    """大键琴：脉冲+短衰减+古老感"""
    t = np.linspace(0, dur, int(SR*dur), endpoint=False)
    attack = np.minimum(t / 0.002, 1.0)
    env = attack * np.exp(-t * 3.5)
    wave = (
        np.sin(2*np.pi*freq*t) * 1.0 +
        np.sin(2*np.pi*freq*2*t) * 0.55 +
        np.sin(2*np.pi*freq*3*t) * 0.30 +
        np.sin(2*np.pi*freq*4*t) * 0.18 +
        # 加入方波成分增加"古老"质感
        np.sign(np.sin(2*np.pi*freq*t)) * 0.05
    ) * env * vol
    return wave

def marimba(freq, dur, vol=0.32):
    """木琴（Minecraft 音符盒感）"""
    t = np.linspace(0, dur, int(SR*dur), endpoint=False)
    env = np.exp(-t * 6.0)
    wave = (
        np.sin(2*np.pi*freq*t) * 1.0 +
        np.sin(2*np.pi*freq*4*t) * 0.4 +
        np.sin(2*np.pi*freq*6.7*t) * 0.2
    ) * env * vol
    return wave

def glass_harmonica(freq, dur, vol=0.25):
    """玻璃琴：高频+缓慢衰减+柔润"""
    t = np.linspace(0, dur, int(SR*dur), endpoint=False)
    env = np.exp(-t * 1.5)
    vibrato = 1 + 0.003 * np.sin(2*np.pi*6*t)
    wave = (
        np.sin(2*np.pi*freq*t*vibrato) * 1.0 +
        np.sin(2*np.pi*freq*2*t) * 0.3 +
        np.sin(2*np.pi*freq*3*t) * 0.15
    ) * env * vol
    return wave

# ===== 渲染函数 =====

beat = 0.45

variant_b = [
    ('C5', 1), ('B4', 1), ('G4', 1),
    ('D4/C4', 1),
    ('D4', 1), ('E4', 1), ('D4', 1), ('G4', 2),
]

INSTRUMENTS = [
    ('Music Box', music_box, 0.30),
    ('Kalimba', kalimba, 0.30),
    ('Harp', harp, 0.30),
    ('Synth Pad (C418)', synth_pad, 0.45),  # pad 需要更长衰减
    ('Dulcimer', dulcimer, 0.30),
    ('Harpsichord', harpsichord, 0.30),
    ('Marimba (音符盒感)', marimba, 0.30),
    ('Glass Harmonica', glass_harmonica, 0.35),
]

def render_variant(melody, synth_func, decay_dur):
    out = []
    out.append(np.zeros(int(SR * 0.3)))  # 开头静音
    for note, beats in melody:
        dur = beat * beats
        if '/' in note:
            freqs = [NOTE_FREQ[n] for n in note.split('/')]
            # 和弦：每个音单独合成后混合
            chord = np.zeros(int(SR*dur))
            for f in freqs:
                chord += synth_func(f, dur, vol=0.20)
            out.append(chord)
        else:
            freq = NOTE_FREQ[note]
            out.append(synth_func(freq, dur))
        out.append(np.zeros(int(SR * 0.03)))  # 衔接
    audio = np.concatenate(out)
    audio = audio / np.max(np.abs(audio)) * 0.7
    # 末尾 fade
    fade_len = int(SR * 0.5)
    if len(audio) > fade_len:
        audio[-fade_len:] *= np.linspace(1, 0, fade_len)
    return audio.astype(np.float32)

# 渲染所有乐器版本
versions = []
for name, func, decay_dur in INSTRUMENTS:
    audio = render_variant(variant_b, func, decay_dur)
    versions.append((name, audio))
    print(f"  {name}: {len(audio)/SR:.2f}s")

# 拼接所有版本，每个之间留 1.2 秒静音
silence = np.zeros(int(SR * 1.2), dtype=np.float32)
parts = []
for i, (name, audio) in enumerate(versions):
    parts.append(audio)
    if i < len(versions) - 1:
        parts.append(silence)

final = np.concatenate(parts)
sf.write('/home/z/my-project/download/melody_instruments.wav', final, SR)

print(f"\nWrote melody_instruments.wav")
print(f"Total: {len(final)/SR:.2f}s")
print(f"\n时间索引：")
t = 0
for name, audio in versions:
    print(f"  {t:6.2f}s - {t + len(audio)/SR:6.2f}s : {name}")
    t += len(audio)/SR + 1.2

#!/usr/bin/env python3
"""
将用户给的旋律渲染为 WAV 听一下感觉。
旋律：
  C5 B4 G4 D4/C4 C4 D4 C4 G4
  C5 B4 G4 D4/C4 D4 E4 D4 G4
"""
import numpy as np
import soundfile as sf
from scipy.io import wavfile

# 音名 -> 频率（A4=440Hz 等律）
NOTE_FREQ = {
    'C4': 261.63, 'D4': 293.66, 'E4': 329.63, 'F4': 349.23,
    'G4': 392.00, 'A4': 440.00, 'B4': 493.88,
    'C5': 523.25, 'D5': 587.33, 'E5': 659.25,
    'C3': 130.81, 'G3': 196.00, 'D3': 146.83,
}

SR = 22050

def synth_note(freq, dur_sec, vol=0.3, decay=6.0):
    """柔和钢琴+正弦合成音色"""
    t = np.linspace(0, dur_sec, int(SR*dur_sec), endpoint=False)
    # 主频 + 二次谐波 + 三次（弱）
    env = np.exp(-t * decay)
    wave = (
        np.sin(2*np.pi*freq*t) * 1.0 +
        np.sin(2*np.pi*freq*2*t) * 0.25 +
        np.sin(2*np.pi*freq*3*t) * 0.08
    ) * env * vol
    return wave

def synth_chord(freqs, dur_sec, vol=0.18, decay=4.0):
    """和弦（多个音同时）"""
    t = np.linspace(0, dur_sec, int(SR*dur_sec), endpoint=False)
    env = np.exp(-t * decay)
    wave = np.zeros_like(t)
    for f in freqs:
        wave += np.sin(2*np.pi*f*t) * 1.0 + np.sin(2*np.pi*f*2*t) * 0.2
    return wave * env * vol / len(freqs)

# 用户给的旋律：D4/C4 表示同时（或快速连音）
# 我把它解读为同时弹奏（D-C 双音），因为正斜杠常表示和弦
# 但也可能是过渡音。我做两个版本：
# 版本A：D4/C4 视为同时和弦
# 版本B：D4/C4 视为快速过渡（D 1/4 时长 + C 1/4 时长）

# 我选版本A，因为它听起来更像"先民遗产的和声感"

# 旋律序列：(note, duration_in_beats)
beat = 0.5  # 0.5秒/拍，120bpm

melody_a = [
    # 第一行
    ('C5', 1), ('B4', 1), ('G4', 1),
    ('D4/C4', 1),  # 同时
    ('C4', 1), ('D4', 1), ('C4', 1), ('G4', 2),
    # 第二行
    ('C5', 1), ('B4', 1), ('G4', 1),
    ('D4/C4', 1),
    ('D4', 1), ('E4', 1), ('D4', 1), ('G4', 2),
]

# 版本B：D4/C4 视为快速连音
melody_b = [
    ('C5', 1), ('B4', 1), ('G4', 1),
    ('D4', 0.5), ('C4', 0.5),
    ('C4', 1), ('D4', 1), ('C4', 1), ('G4', 2),
    ('C5', 1), ('B4', 1), ('G4', 1),
    ('D4', 0.5), ('C4', 0.5),
    ('D4', 1), ('E4', 1), ('D4', 1), ('G4', 2),
]

def render(melody, decay=4.0, add_pad=True):
    out = []
    for note, beats in melody:
        dur = beat * beats
        if '/' in note:
            # 和弦
            freqs = [NOTE_FREQ[n] for n in note.split('/')]
            out.append(synth_chord(freqs, dur, decay=decay))
        else:
            freq = NOTE_FREQ[note]
            out.append(synth_note(freq, dur, decay=decay))
        # 加一点微小间隔（衔接，不连音）
        silence = np.zeros(int(SR * 0.02))
        out.append(silence)
    audio = np.concatenate(out)
    if add_pad:
        # 加底层 pad（C 大调持续低音 G3）
        pad_dur = len(audio) / SR
        t = np.linspace(0, pad_dur, len(audio), endpoint=False)
        pad = (
            np.sin(2*np.pi*NOTE_FREQ['G3']*t) * 0.06 +
            np.sin(2*np.pi*NOTE_FREQ['C3']*t) * 0.04
        ) * np.exp(-t * 0.3)
        audio = audio + pad
    # 归一化
    audio = audio / np.max(np.abs(audio)) * 0.7
    return audio.astype(np.float32)

# 渲染两个版本
audio_a = render(melody_a, decay=4.0)
audio_b = render(melody_b, decay=5.5)  # 第二版稍亮

# 中间留 1 秒静音
silence = np.zeros(int(SR * 1.0), dtype=np.float32)
final = np.concatenate([audio_a, silence, audio_b])

# 末尾长 fade out
fade_len = int(SR * 1.5)
fade = np.linspace(1, 0, fade_len)
final[-fade_len:] *= fade

sf.write('/home/z/my-project/download/melody_demo.wav', final, SR)
print(f"Wrote melody_demo.wav, total duration: {len(final)/SR:.2f}s")
print(f"Version A (chord): 0.00 - {len(audio_a)/SR:.2f}s")
print(f"Version B (split): {len(audio_a)/SR + 1:.2f}s - end")

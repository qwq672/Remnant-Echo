#!/usr/bin/env python3
"""
合成人声 Demo —— 回答项目方"能否是合成音（例如蔚蓝或传说之下）"。

两种合成人声风格：
- Celeste 式（蔚蓝）：锯齿波源 + 三并联形态共振滤波（"aah" 元音）+ 颤音 + 滑音 + 双失谐 + Schroeder 混响
- Undertale 式（传说之下）：脉冲波 + 强颤音 + 5bit 量化 + 低通 + 回声延迟

结构（5 段）：
1. 蔚蓝式人声 · 前段变体 B（kalimba 轻伴奏）
2. 传说之下式芯片人声 · 前段变体 B（kalimba 轻伴奏）
3. 蔚蓝式人声 · 后段（E4→C5 上行六度大跳 = 人声高光）
4. 玩家完成版 · 蔚蓝式：音乐盒独奏前段（M. 的机械遗物）→ 人声在後段进入 → C4 长主音解决（"oo" 元音收束）
5. 玩家完成版 · 传说之下式：同结构，芯片人声
"""
import numpy as np
import soundfile as sf
from scipy.signal import lfilter

NOTE_FREQ = {
    'C4': 261.63, 'D4': 293.66, 'E4': 329.63, 'G4': 392.00,
    'B4': 493.88, 'C5': 523.25, 'D5': 587.33,
    'C3': 130.81, 'G3': 196.00,
}
SR = 22050
BEAT = 0.52
GLIDE = 0.07      # 滑音时长
VIB_RATE = 5.5    # 颤音频率 Hz

# ---------------- 旋律数据 ----------------
# 前段变体 B（lead = 人声唱的音；和弦处人声取冠音 D4）
lead_front_b = [('C5', 1), ('B4', 1), ('G4', 1), ('D4', 1),
               ('D4', 1), ('E4', 1), ('D4', 1), ('G4', 2)]
back_front_b = [('C5', 1), ('B4', 1), ('G4', 1), ('D4/C4', 1),
                ('D4', 1), ('E4', 1), ('D4', 1), ('G4', 2)]
# 后段（和弦处取 D4，结尾双音取 D5 冠音）
lead_post = [('C5', 1), ('B4', 1), ('G4', 1), ('D4', 1), ('D4', 1),
             ('E4', 1), ('C5', 1), ('D5', 2)]
back_post = [('C5', 1), ('B4', 1), ('G4', 1), ('D4/C4', 1), ('D4/C4', 1),
             ('E4', 1), ('C5', 1), ('D5/B4', 2)]
# C4 长主音解决
lead_completion = [('C4', 6)]

# ---------------- 伴奏乐器（沿用已有音色） ----------------
def music_box(freq, dur, vol=0.30):
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    env = np.exp(-t * 8.0)
    return (np.sin(2*np.pi*freq*t) + 0.6*np.sin(2*np.pi*freq*3*t)
            + 0.3*np.sin(2*np.pi*freq*5.4*t) + 0.15*np.sin(2*np.pi*freq*8.2*t)) * env * vol

def kalimba(freq, dur, vol=0.30):
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    env = np.exp(-t * 4.5)
    vib = 1 + 0.005 * np.sin(2*np.pi*5*t)
    return (np.sin(2*np.pi*freq*t*vib) + 0.35*np.sin(2*np.pi*freq*2*t)
            + 0.15*np.sin(2*np.pi*freq*4*t)) * env * vol

def render_backing(notes, func, vol_scale=1.0):
    """伴奏（含和弦）逐音渲染"""
    out = []
    for note, beats in notes:
        dur = BEAT * beats
        if '/' in note:
            wave = np.zeros(int(SR * dur))
            for n in note.split('/'):
                wave += func(NOTE_FREQ[n], dur, vol=0.16 * vol_scale)
        else:
            wave = func(NOTE_FREQ[note], dur, vol=0.30 * vol_scale)
        out.append(wave)
        out.append(np.zeros(int(SR * 0.03)))
    return np.concatenate(out)

# ---------------- 人声合成核心 ----------------
def build_phrase(notes, vib_cents, vib_onset, attack, release, legato_floor=0.05):
    """把整句人声构造成：频率轨迹 + 幅度包络（全句连续，方便统一滤波）"""
    f_track, a_track = [], []
    f_prev = None
    for note, beats in notes:
        n_samples = int(SR * BEAT * beats)
        f0 = NOTE_FREQ[note]
        t = np.arange(n_samples) / SR
        # 滑音：句首前 70ms 从上一个音滑入
        f = np.full(n_samples, f0)
        if f_prev is not None and n_samples > int(SR * GLIDE):
            glide = int(SR * GLIDE)
            ramp = np.linspace(0, 1, glide)
            f[:glide] = f_prev * (f0 / f_prev) ** ramp
        # 颤音：延迟起振（onset 内渐强）
        onset = np.clip(t / vib_onset, 0, 1) ** 2
        f = f * 2 ** (vib_cents / 1200 * np.sin(2*np.pi*VIB_RATE*t) * onset)
        # 幅度包络
        env = np.ones(n_samples)
        a_len = min(int(SR * attack), n_samples // 2)
        r_len = min(int(SR * release), n_samples // 2)
        env[:a_len] = np.linspace(0, 1, a_len)
        env[n_samples - r_len:] = np.linspace(1, legato_floor, r_len)
        if f_prev is None:
            env[:a_len] *= np.linspace(0.0, 1.0, a_len)  # 句首淡入
        f_track.append(f)
        a_track.append(env)
        f_prev = f0
    return np.concatenate(f_track), np.concatenate(a_track)

def saw_from_freq(f):
    ph = np.cumsum(f) / SR * 2 * np.pi
    frac = (ph / (2*np.pi)) % 1.0
    return 2 * frac - 1

def tri_from_freq(f):
    ph = np.cumsum(f) / SR * 2 * np.pi
    frac = (ph / (2*np.pi)) % 1.0
    return 2 * np.abs(2 * frac - 1) - 1

def pulse_from_freq(f, duty=0.25):
    ph = np.cumsum(f) / SR * 2 * np.pi
    frac = (ph / (2*np.pi)) % 1.0
    return np.where(frac < duty, 1.0, -1.0)

def bp(x, fc, q):
    """RBJ 带通（恒定峰值增益）"""
    w0 = 2 * np.pi * fc / SR
    alpha = np.sin(w0) / (2 * q)
    b = [alpha, 0, -alpha]
    a = [1 + alpha, -2 * np.cos(w0), 1 - alpha]
    return lfilter(b, a, x)

VOWELS = {
    'ah': [(800, 1.00, 10), (1220, 0.55, 12), (2600, 0.25, 14)],
    'oo': [(300, 1.00, 10), (870, 0.50, 12), (2250, 0.25, 14)],
}

def celeste_voice(notes, vowel='ah', vol=0.55):
    """蔚蓝式形态共振人声：双失谐锯齿波 + 3 形态带通 + 包络"""
    f, env = build_phrase(notes, vib_cents=22, vib_onset=0.25,
                          attack=0.05, release=0.15)
    # 双失谐叠加（中心 + ±12 cents）
    src = saw_from_freq(f) + 0.5 * saw_from_freq(f * 2**(12/1200)) \
        + 0.5 * saw_from_freq(f * 2**(-12/1200))
    src /= 2.0
    voiced = np.zeros_like(src)
    for fc, g, q in VOWELS[vowel]:
        voiced += g * bp(src, fc, q)
    return voiced * env * vol

def chip_voice(notes, vol=0.5):
    """传说之下式芯片人声：脉冲+三角混合 + 5bit 量化 + 低通"""
    f, env = build_phrase(notes, vib_cents=30, vib_onset=0.12,
                          attack=0.02, release=0.08, legato_floor=0.08)
    src = 0.8 * pulse_from_freq(f, duty=0.25) + 0.3 * tri_from_freq(f)
    # 5bit 量化
    src = np.round(src * 15) / 15
    # 一阶低通 ~6kHz
    fc = 6000
    alpha = 1 - np.exp(-2*np.pi*fc/SR)
    src = lfilter([alpha], [1, -(1-alpha)], src)
    # 回声延迟 125ms, feedback 0.3
    D = int(0.125 * SR)
    a = np.zeros(D + 1); a[0] = 1; a[D] = -0.3
    src = lfilter([1.0], a, src)
    return src * env * vol

# ---------------- Schroeder 混响 ----------------
def reverb(x, wet=0.35):
    combs = [1373, 1425, 1315, 1254]
    fb = 0.82
    y = np.zeros_like(x)
    for D in combs:
        a = np.zeros(D + 1); a[0] = 1; a[D] = -fb
        y += 0.25 * lfilter([1.0], a, x)
    for D, g in [(110, 0.7), (37, 0.7)]:
        b = np.zeros(D + 1); b[0] = -g; b[D] = 1
        a = np.zeros(D + 1); a[0] = 1; a[D] = -g
        y = lfilter(b, a, y)
    return x + wet * y

def normalize_fade(audio, peak=0.72, fade=0.8):
    audio = audio / np.max(np.abs(audio)) * peak
    n = int(SR * fade)
    if len(audio) > n:
        audio[-n:] *= np.linspace(1, 0, n)
    return audio.astype(np.float32)

# ---------------- 组装 5 个段落 ----------------
def mix(voice, backing, backing_gain=1.0, wet=0.35, tail=1.2):
    """人声 + 伴奏混音（伴奏已含自己的衰减），加混响和尾部空间"""
    n = max(len(voice), len(backing)) + int(SR * tail)
    mixdown = np.zeros(n)
    mixdown[:len(voice)] += voice
    mixdown[:len(backing)] += backing * backing_gain
    mixdown = reverb(mixdown, wet=wet)
    return normalize_fade(mixdown, fade=1.0)

sections = []

# 1. 蔚蓝式人声 · 前段变体 B
v = celeste_voice(lead_front_b)
b = render_backing(back_front_b, kalimba)
sections.append(('1. Celeste-style vocal (Ah) - Variant B', mix(v, b, 0.6, wet=0.4)))

# 2. 传说之下式芯片人声 · 前段变体 B
v = chip_voice(lead_front_b)
b = render_backing(back_front_b, kalimba)
sections.append(('2. Undertale-style chip voice - Variant B', mix(v, b, 0.55, wet=0.15)))

# 3. 蔚蓝式人声 · 后段（E4→C5 大跳）
v = celeste_voice(lead_post)
b = render_backing(back_post, kalimba)
sections.append(('3. Celeste-style vocal - Post section (E4->C5 leap)', mix(v, b, 0.6, wet=0.45)))

def full_completion(voice_func, voice_vol, wet, vowel='ah'):
    """玩家完成版：音乐盒前段（无人声）→ 人声进入后段 → C4 长主音"""
    part1 = render_backing(back_front_b, music_box, vol_scale=1.0)
    gap1 = np.zeros(int(SR * 0.35))
    v = voice_func(lead_post + lead_completion, vol=voice_vol) if voice_func is not chip_voice \
        else voice_func(lead_post + lead_completion, vol=voice_vol)
    # C4 解决的人声单独渲染（蔚蓝式换 "oo" 元音；芯片式保持）
    if voice_func is celeste_voice:
        v = np.concatenate([celeste_voice(lead_post, vol=voice_vol),
                            celeste_voice(lead_completion, vowel='oo', vol=voice_vol)])
    else:
        v = chip_voice(lead_post + lead_completion, vol=voice_vol)
    part2_back = render_backing(back_post, music_box, vol_scale=0.8)
    c4_back = music_box(NOTE_FREQ['C4'], BEAT * 6 + 0.8, vol=0.24)
    # 音乐盒 C4 与人声解决对齐
    back2 = np.zeros(len(v))
    back2[:len(part2_back)] += part2_back
    off = int(BEAT * 8 * SR) + int(SR * 0.03 * 8)  # 后段总长近似
    # 更稳妥：把 C4 伴奏放在人声后段结束处 —— 直接按渲染长度对齐
    start = len(part2_back)
    seg = c4_back[:max(0, len(back2) - start)]
    back2[start:start+len(seg)] += seg
    mixdown = np.zeros(len(v) + int(SR * 1.5))
    mixdown[:len(v)] += v
    mixdown[:len(back2)] += back2 * 0.9
    out = np.concatenate([part1, gap1, mixdown])
    return normalize_fade(reverb(out, wet=wet), fade=2.0)

# 4. 玩家完成版 · 蔚蓝式
sections.append(('4. Player-completion version - Celeste-style (music box -> vocal -> C4)',
                 full_completion(celeste_voice, 0.55, 0.45)))

# 5. 玩家完成版 · 传说之下式
sections.append(('5. Player-completion version - Undertale-style (music box -> chip voice -> C4)',
                 full_completion(chip_voice, 0.5, 0.18)))

# ---------------- 输出 ----------------
gap = np.zeros(int(SR * 1.6), dtype=np.float32)
parts = []
for i, (name, audio) in enumerate(sections):
    print(f"  {name}: {len(audio)/SR:.2f}s")
    parts.append(audio)
    if i < len(sections) - 1:
        parts.append(gap)

final = np.concatenate(parts)
final = final / np.max(np.abs(final)) * 0.75
out_path = '/home/z/my-project/download/melody_synthetic_voice.wav'
sf.write(out_path, final, SR)

print(f"\nWrote {out_path}")
print(f"Total: {len(final)/SR:.2f}s")
print("\n时间索引：")
t = 0
for name, audio in sections:
    print(f"  {t:6.2f}s - {t + len(audio)/SR:6.2f}s : {name}")
    t += len(audio)/SR + 1.6

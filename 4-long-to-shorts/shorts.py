#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
shorts.py — يحوّل فيديو طويل لمقاطع شورتس/ريلز ٩:١٦ بكابشن محروق.
بيشتغل مع ffmpeg، وبيستخدم faster-whisper لو متسطّب (مجاني، على الجهاز).

أمثلة:
  python3 shorts.py --input long.mp4 --outdir out --json
  python3 shorts.py --input long.mp4 --outdir out --transcript talk.txt --max 45 --count 3
"""
import argparse, json, os, re, shutil, subprocess, sys, tempfile

# ffmpeg and ffprobe have to be on PATH. The script only reads the video and writes clips.
FFMPEG = shutil.which('ffmpeg') or 'ffmpeg'
FFPROBE = shutil.which('ffprobe') or 'ffprobe'
# The caption font. Any font installed on the machine works; this one ships with Noto.
FONT = 'Noto Naskh Arabic'


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def duration(path):
    r = run([FFPROBE, '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', path])
    try:
        return float(r.stdout.strip())
    except ValueError:
        return 0.0


def speech_segments(path, noise='-35dB', min_silence=0.55):
    """يرجّع المقاطع اللي فيها صوت/كلام (بين فترات السكوت)."""
    r = run([FFMPEG, '-hide_banner', '-i', path, '-af',
             'silencedetect=noise=%s:d=%s' % (noise, min_silence), '-f', 'null', '-'])
    log = r.stderr
    starts = [float(x) for x in re.findall(r'silence_start: ([\d.]+)', log)]
    ends = [float(x) for x in re.findall(r'silence_end: ([\d.]+)', log)]
    total = duration(path)
    segs, cur = [], 0.0
    for s, e in zip(starts, ends):
        if s - cur > 1.0:
            segs.append((cur, s))
        cur = e
    if total - cur > 1.0:
        segs.append((cur, total))
    return segs or [(0.0, total)]


def build_clips(segs, max_s):
    clips, cur = [], None
    for s, e in segs:
        if cur is None:
            cur = [s, e]
        elif e - cur[0] <= max_s:
            cur[1] = e
        else:
            clips.append(tuple(cur)); cur = [s, e]
    if cur:
        clips.append(tuple(cur))
    return [c for c in clips if c[1] - c[0] >= 5]


def pick(clips, n):
    if len(clips) <= n:
        return clips
    step = len(clips) / float(n)
    return [clips[int(i * step)] for i in range(n)]


def whisper_segments(path, lang, model_size):
    try:
        from faster_whisper import WhisperModel
    except Exception:
        return None
    model = WhisperModel(model_size, device='cpu', compute_type='int8')
    segs, _ = model.transcribe(path, language=lang, vad_filter=True)
    return [(s.start, s.end, s.text.strip()) for s in segs]


def transcript_timeline(text, total):
    """يوزّع النص الجاهز على مدة الفيديو كله حسب عدد الحروف."""
    parts = [p.strip() for p in re.split(r'(?<=[.!؟،:])\s+|\n+', text) if p.strip()]
    if not parts:
        return []
    total_chars = sum(len(p) for p in parts) or 1
    out, t = [], 0.0
    for p in parts:
        d = max(0.5, total * len(p) / total_chars)
        out.append((t, t + d, p)); t += d
    return out


def cues_for_window(tl, start, end):
    """ياخد الجزء من النص اللي بيوافق المقطع بس."""
    cues = []
    for s, e, txt in tl:
        if e <= start or s >= end:
            continue
        cs, ce = max(s, start) - start, min(e, end) - start
        if ce - cs > 0.3:
            cues.append((cs, ce, txt))
    return cues


def fmt_time(t):
    h = int(t // 3600); m = int((t % 3600) // 60); s = t % 60
    return '%d:%02d:%05.2f' % (h, m, s)


def fmt_srt(t):
    total_ms = int(round(max(0.0, t) * 1000))
    ms = total_ms % 1000; sec = (total_ms // 1000) % 60
    mn = (total_ms // 60000) % 60; h = total_ms // 3600000
    return '%02d:%02d:%02d,%03d' % (h, mn, sec, ms)


def wrap(text, width=26, max_lines=3):
    words, lines, cur = text.split(), [], ''
    for w in words:
        if len(cur) + len(w) + 1 <= width:
            cur = (cur + ' ' + w).strip()
        else:
            lines.append(cur); cur = w
    if cur:
        lines.append(cur)
    return '\\N'.join(lines[:max_lines])


def write_ass(path, cues, font=FONT, size=62):
    head = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, OutlineColour, BackColour, Bold, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,%s,%d,&H00FFFFFF,&H00000000,&H80000000,-1,1,3,1,2,50,50,230,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
""" % (font, size)
    body = ''
    for s, e, txt in cues:
        body += 'Dialogue: 0,%s,%s,Cap,,0,0,0,,%s\n' % (fmt_time(s), fmt_time(e), wrap(txt))
    open(path, 'w', encoding='utf-8').write(head + body)


def write_srt(path, cues):
    out = ''
    for i, (s, e, txt) in enumerate(cues, 1):
        out += '%d\n%s --> %s\n%s\n\n' % (i, fmt_srt(s), fmt_srt(e), txt)
    open(path, 'w', encoding='utf-8').write(out)


def render(src, start, end, out, ass_path):
    vf = ('[0:v]split[a][b];[a]scale=1080:1920:force_original_aspect_ratio=increase,'
          'crop=1080:1920,gblur=sigma=25[bg];[b]scale=1080:-2[fg];'
          '[bg][fg]overlay=(W-w)/2:(H-h)/2,subtitles=%s[v]' % ass_path)
    cmd = [FFMPEG, '-hide_banner', '-loglevel', 'error', '-y',
           '-ss', '%.2f' % start, '-to', '%.2f' % end, '-i', src,
           '-filter_complex', vf, '-map', '[v]', '-map', '0:a?',
           '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '23', '-pix_fmt', 'yuv420p',
           '-c:a', 'aac', '-b:a', '128k', '-movflags', '+faststart', out]
    r = run(cmd)
    return r.returncode == 0, (r.stderr or '')[-800:]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--input', required=True)
    ap.add_argument('--outdir', required=True)
    ap.add_argument('--max', type=int, default=60)
    ap.add_argument('--count', type=int, default=5)
    ap.add_argument('--lang', default='ar')
    ap.add_argument('--transcript', default=None, help='ملف نص جاهز بدل whisper')
    ap.add_argument('--model', default='small', help='حجم موديل whisper: tiny/base/small/medium')
    ap.add_argument('--json', action='store_true')
    a = ap.parse_args()

    if not os.path.exists(a.input):
        print(json.dumps({'ok': False, 'error': 'الفيديو مش موجود: ' + a.input}, ensure_ascii=False)); return 1
    os.makedirs(a.outdir, exist_ok=True)
    work = tempfile.mkdtemp(prefix='shorts_')

    segs = speech_segments(a.input)
    clips = pick(build_clips(segs, a.max), a.count)
    if not clips:
        print(json.dumps({'ok': False, 'error': 'مفيش مقاطع كلام اتلقت في الفيديو'}, ensure_ascii=False)); return 1

    base_text, timeline = None, None
    if a.transcript:
        base_text = open(a.transcript, encoding='utf-8').read().strip()
        timeline = transcript_timeline(base_text, duration(a.input))

    results, method = [], ('transcript' if base_text else 'whisper')
    for i, (start, end) in enumerate(clips, 1):
        name = 'short_%02d' % i
        raw = os.path.join(work, name + '_raw.mp4')
        run([FFMPEG, '-hide_banner', '-loglevel', 'error', '-y', '-ss', '%.2f' % start,
             '-to', '%.2f' % end, '-i', a.input, '-c', 'copy', raw])
        cues = None
        if timeline:
            cues = cues_for_window(timeline, start, end)
        if cues is None:
            ws = whisper_segments(raw, a.lang, a.model)
            if ws:
                cues = ws
        cues = cues or []
        ass = os.path.join(work, name + '.ass')
        write_ass(ass, cues)
        out = os.path.join(a.outdir, name + '.mp4')
        ok, err = render(a.input, start, end, out, ass)
        srt = os.path.join(a.outdir, name + '.srt')
        write_srt(srt, cues)
        txt = os.path.join(a.outdir, name + '.txt')
        open(txt, 'w', encoding='utf-8').write(' '.join(c[2] for c in cues).strip() + '\n')
        results.append({'index': i, 'file': out, 'start': round(start, 2), 'end': round(end, 2),
                        'seconds': round(end - start, 1), 'caption': ' '.join(c[2] for c in cues)[:300],
                        'srt': srt, 'captionFile': txt, 'rendered': ok,
                        'error': None if ok else err})

    out = {'ok': all(r['rendered'] for r in results), 'input': a.input, 'clips': results,
           'captionsFrom': method, 'speechSegments': len(segs)}
    print(json.dumps(out, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    sys.exit(main())

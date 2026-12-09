import json
import os
import re
import requests
import subprocess

FREESOUND_API_KEY = os.getenv("FREESOUND_API_KEY", "vmLAM5XzYpjJffKTxd1bAfOuky5M9ubehllRfCgL")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "AQ.Ab8RN6Jv5hKg5flCXs-XosjTYE7je2Xy3a5iErEzJB8_aSxvUQ")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
SEARCH_URL = "https://freesound.org/apiv2/search/text/"

MUSIC_BLACKLIST = {
    "music", "melody", "song", "vocal", "vocals", "singing", "choir",
    "guitar", "piano", "flute", "violin", "sitar", "tabla", "indian",
    "chord", "chords", "bpm", "synthwave", "beat", "hiphop", "techno",
    "orchestra", "solo", "instrument", "riff", "acoustic", "raga",
}


def _call_gemini(prompt):
    """Panggil Gemini REST API tanpa library tambahan. Return None jika API key kosong/gagal."""
    if not GEMINI_API_KEY:
        return None
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent"
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.2},
    }
    try:
        resp = requests.post(url, params={"key": GEMINI_API_KEY}, json=payload, timeout=15)
        resp.raise_for_status()
        return resp.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
    except Exception as e:
        print(f"[GEMINI WARN] {e}")
        return None


def _gemini_synonyms(query):
    """Minta Gemini membuat 3 query sinonim pendek (2-3 kata) yang cocok untuk Freesound."""
    prompt = (
        f"You are a sound designer searching Freesound.org for cinematic sci-fi/horror SFX.\n"
        f"Original query: '{query}'\n"
        f"Give 3 short alternative search queries (2 to 3 simple English words each) that will find "
        f"the exact sound effect (NO music, NO instruments, NO vocals).\n"
        f"Reply ONLY as a JSON list of strings, e.g. [\"metal creak\", \"ship groan\", \"iron stress\"]."
    )
    text = _call_gemini(prompt)
    if not text:
        return []
    match = re.search(r"\[.*?\]", text, re.S)
    if not match:
        return []
    try:
        items = json.loads(match.group(0))
        return [str(x).strip() for x in items if str(x).strip()][:3]
    except Exception:
        return []


def _gemini_pick_best(query, candidates):
    """Minta Gemini memilih ID klip Freesound yang paling cocok, atau NONE jika semua melenceng."""
    lines = []
    for c in candidates:
        tags = ", ".join(c.get("tags", [])[:8])
        desc = (c.get("description") or "").replace("\n", " ")[:90]
        lines.append(f"- ID {c['id']} | {c['name']} | {c.get('duration', 0):.1f}s | tags: [{tags}] | {desc}")
    prompt = (
        f"Pick the single best Freesound audio clip for this cinematic sci-fi/horror SFX request: '{query}'.\n"
        f"Reject any music, melody, singing, Indian/ethnic instruments, or unrelated sounds.\n"
        f"Candidates:\n" + "\n".join(lines) + "\n\n"
        f"Reply ONLY with the numeric ID (e.g. 123456), or NONE if none of them fit."
    )
    text = _call_gemini(prompt)
    if not text or "NONE" in text.upper():
        return None
    m = re.search(r"\b(\d+)\b", text)
    if not m:
        return None
    chosen_id = int(m.group(1))
    for c in candidates:
        if c["id"] == chosen_id:
            return c
    return None


def _is_clean_sfx(item, query):
    """Tolak klip bertag musik/instrumen kecuali query memang memintanya."""
    q_words = set(query.lower().split())
    tags = {t.lower() for t in item.get("tags", [])}
    name_words = set(re.findall(r"[a-z]+", item.get("name", "").lower()))
    blocked = MUSIC_BLACKLIST - q_words
    return not ((tags | name_words) & blocked)


def _search(query, max_duration, use_filter=True):
    params = {
        "query": query,
        "fields": "id,name,tags,description,previews,duration",
        "sort": "score",
        "page_size": 12,
        "token": FREESOUND_API_KEY,
    }
    if use_filter:
        params["filter"] = f"duration:[0.3 TO {max_duration}]"
    resp = requests.get(SEARCH_URL, params=params, timeout=15)
    resp.raise_for_status()
    results = resp.json().get("results", [])
    return [r for r in results if r.get("previews", {}).get("preview-hq-mp3")]


def fetch_sfx(query, out_path, max_duration=12.0, fallbacks=None):
    """Cari 1 klip Freesound: sort by score + filter anti-musik + reranking & sinonim via Gemini."""
    if os.path.exists(out_path):
        return out_path

    tried = set()
    queue = [query] + list(fallbacks or [])
    expanded_with_gemini = False

    while queue:
        q = queue.pop(0).strip()
        if not q or q in tried:
            continue
        tried.add(q)

        for use_filter in (True, False):
            raw = _search(q, max_duration, use_filter)
            clean = [r for r in raw if _is_clean_sfx(r, query)]
            if not clean:
                continue

            chosen = _gemini_pick_best(query, clean[:10]) if GEMINI_API_KEY else clean[0]
            if chosen:
                preview_url = chosen["previews"]["preview-hq-mp3"]
                with open(out_path, "wb") as f:
                    f.write(requests.get(preview_url, timeout=20).content)
                print(f"[SFX] '{query}' -> ID {chosen['id']} '{chosen['name']}' (query: '{q}')")
                return out_path

        if not queue and not expanded_with_gemini:
            expanded_with_gemini = True
            syns = _gemini_synonyms(query)
            if syns:
                print(f"[GEMINI] Sinonim untuk '{query}': {syns}")
                queue.extend(syns)

    raise RuntimeError(f"Audio cocok tidak ditemukan untuk query: '{query}'")

VO_GAP = 0.15
VO_PITCH = "-8Hz"


def _srt_time(sec):
    ms = int(round(sec * 1000))
    return f"{ms // 3600000:02d}:{(ms // 60000) % 60:02d}:{(ms // 1000) % 60:02d},{ms % 1000:03d}"


def generate_vo_and_srt(text, out_mp3, out_srt, voice="en-US-ChristopherNeural", rate="-5%", gap=None, pitch=None):
    """VO per kalimat: hening ujung dipangkas, disambung jeda pendek, SRT dihitung dari durasi nyata."""
    gap = VO_GAP if gap is None else gap
    pitch = VO_PITCH if pitch is None else pitch
    sentences = [s.strip() for s in re.split(r"(?<=[.!?…])\s+", text.strip()) if s.strip()]
    if not sentences:
        return
    stem = os.path.splitext(out_mp3)[0]
    parts, durs = [], []

    for i, sent in enumerate(sentences):
        raw = f"{stem}_part{i}.mp3"
        trimmed = f"{stem}_part{i}_t.mp3"
        subprocess.run(["edge-tts", "--voice", voice, f"--rate={rate}", f"--pitch={pitch}",
                        "--text", sent, "--write-media", raw], check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        af = ("silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.03,areverse,"
              "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.06,areverse")
        subprocess.run(["ffmpeg", "-y", "-i", raw, "-af", af, "-c:a", "libmp3lame", "-q:a", "3", trimmed],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        use = raw
        if os.path.exists(trimmed) and os.path.getsize(trimmed) > 0:
            try:
                if _audio_duration(trimmed) > 0.15:
                    use = trimmed
            except ValueError:
                pass
        parts.append(use)
        durs.append(_audio_duration(use))

    cmd = ["ffmpeg", "-y"]
    for p in parts:
        cmd.extend(["-i", p])
    fl = ";".join(f"[{i}:a]apad=pad_dur={gap}[p{i}]" for i in range(len(parts)))
    fl += ";" + "".join(f"[p{i}]" for i in range(len(parts))) + f"concat=n={len(parts)}:v=0:a=1[out]"
    cmd.extend(["-filter_complex", fl, "-map", "[out]", "-c:a", "libmp3lame", "-q:a", "3", out_mp3])
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    t = 0.0
    lines = []
    for i, (sent, d) in enumerate(zip(sentences, durs), start=1):
        lines.append(f"{i}\n{_srt_time(t)} --> {_srt_time(t + d)}\n{sent}\n")
        t += d + gap
    with open(out_srt, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

VO_LEAD = 0.4
VO_TAIL = 0.8
MAX_VO_RATE_PCT = 15


def _audio_duration(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                        "-of", "csv=p=0", path], capture_output=True, text=True)
    return float(r.stdout.strip())


def _shift_srt(path, offset_sec):
    """Geser semua timestamp .srt sebesar offset_sec supaya sinkron dengan VO yang diberi lead-in."""
    if not os.path.exists(path):
        return
    pat = re.compile(r"(\d+):(\d+):(\d+)[,.](\d+)")

    def repl(m):
        h, mi, s, ms = int(m.group(1)), int(m.group(2)), int(m.group(3)), int(m.group(4).ljust(3, "0")[:3])
        total = h * 3600000 + mi * 60000 + s * 1000 + ms + int(round(offset_sec * 1000))
        return f"{total // 3600000:02d}:{(total // 60000) % 60:02d}:{(total // 1000) % 60:02d},{total % 1000:03d}"

    with open(path, "r", encoding="utf-8") as f:
        text = f.read()
    with open(path, "w", encoding="utf-8") as f:
        f.write(pat.sub(repl, text))

def build_scene_audio(scene_duration, vo_text, cues, output_wav,
                      voice="en-US-ChristopherNeural", rate="-5%", cache_dir="../audio/_cache",
                      vo_lead=VO_LEAD, vo_tail=VO_TAIL, pitch=None):
    """Meracik VO + Ambience + SFX dalam 1 scene menjadi WAV berdurasi pas + .srt."""
    os.makedirs(cache_dir, exist_ok=True)
    out_dir = os.path.dirname(output_wav)
    os.makedirs(out_dir, exist_ok=True)

    base_name = os.path.splitext(os.path.basename(output_wav))[0]
    vo_mp3 = os.path.join(cache_dir, f"{base_name}_vo.mp3")
    srt_path = os.path.join(out_dir, f"{base_name}.srt")

    cmd = ["ffmpeg", "-y", "-f", "lavfi", "-i", f"anullsrc=r=44100:cl=stereo:d={scene_duration}"]
    filter_parts = []
    mix_labels = ["[0:a]"]
    input_idx = 1

    if vo_text and vo_text.strip():
        generate_vo_and_srt(vo_text.strip(), vo_mp3, srt_path, voice=voice, rate=rate, pitch=pitch)
        avail = scene_duration - vo_lead - vo_tail
        vo_dur = _audio_duration(vo_mp3)
        if avail > 0 and vo_dur > avail:
            base = 1 + int(rate.replace("%", "")) / 100.0
            pct = min(int(round((base * vo_dur / avail - 1) * 100)), MAX_VO_RATE_PCT)
            fast_rate = f"{pct:+d}%"
            generate_vo_and_srt(vo_text.strip(), vo_mp3, srt_path, voice=voice, rate=fast_rate, pitch=pitch)
            vo_dur = _audio_duration(vo_mp3)
            print(f"[VO] Terlalu panjang, rate disesuaikan {rate} -> {fast_rate} (durasi VO {vo_dur:.2f}s)")
        if vo_dur > avail:
            print(f"[VO WARN] VO {vo_dur:.2f}s melebihi jendela aman {avail:.2f}s. Pangkas teks VO scene ini.")
        _shift_srt(srt_path, vo_lead)
        lead_ms = int(round(vo_lead * 1000))
        cmd.extend(["-i", vo_mp3])
        filter_parts.append(
            f"[{input_idx}:a]atrim=0:{max(0.5, scene_duration - vo_lead)},asetpts=PTS-STARTPTS,"
            f"adelay={lead_ms}|{lead_ms},volume=1.0[vo]"
        )
        mix_labels.append("[vo]")
        input_idx += 1

    for cue in cues:
        safe_name = "".join(c if c.isalnum() else "_" for c in cue["query"])[:32]
        raw_mp3 = os.path.join(cache_dir, f"{safe_name}.mp3")
        try:
            fetch_sfx(cue["query"], raw_mp3,
                      max_duration=max(12.0, cue.get("duration", 5.0) + 2.0),
                      fallbacks=cue.get("fallbacks"))
        except (RuntimeError, requests.RequestException) as e:
            print(f"[SKIP] {e}")
            continue

        cmd.extend(["-i", raw_mp3])
        delay_ms = int(round(cue["time"] * 1000))
        dur = cue.get("duration", max(0.3, scene_duration - cue["time"]))
        vol = cue.get("volume", 0.5)
        label = f"a{input_idx}"
        fade_d = min(0.15, dur * 0.25)
        fade_out_st = max(0.0, dur - fade_d)
        filter_parts.append(
            f"[{input_idx}:a]atrim=0:{dur},asetpts=PTS-STARTPTS,"
            f"afade=t=in:st=0:d={fade_d},afade=t=out:st={fade_out_st}:d={fade_d},"
            f"volume={vol},adelay={delay_ms}|{delay_ms}[{label}]"
        )
        mix_labels.append(f"[{label}]")
        input_idx += 1

    if len(mix_labels) == 1:
        cmd.extend(["-c:a", "pcm_s16le", output_wav])
    else:
        filter_str = ";".join(filter_parts) + f";{''.join(mix_labels)}amix=inputs={len(mix_labels)}:normalize=0[aout]"
        cmd.extend(["-filter_complex", filter_str, "-map", "[aout]", "-t", str(scene_duration),
                    "-c:a", "pcm_s16le", output_wav])

    result = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
    if result.returncode != 0:
        raise RuntimeError("ffmpeg gagal:\n" + result.stderr[-800:])
    print(f"Sukses merender VO + Ambience + SFX + SRT: {output_wav}")

#!/bin/bash
cd "$(dirname "$0")"
FORCE=${FORCE:-0}

echo "=== [1/5] RENDER VISUAL BLENDER (NVIDIA GPU OFFLOAD) ==="
for f in scenes/scene_*.py; do
    base=$(basename "$f" .py)
    if [ "$FORCE" != "1" ] && [ -f "renders/${base}.mp4" ]; then
        echo "Skip visual (sudah ada): renders/${base}.mp4"
        continue
    fi
    echo "Rendering visual: $f"
    __NV_PRIME_RENDER_OFFLOAD=1 __GLX_VENDOR_LIBRARY_NAME=nvidia blender -b -P "$f"
done

echo "=== [2/5] GENERATE VOICEOVER, SRT, & AUTO-SFX API PER SCENE ==="
for a in scenes/audio_*.py; do
    base=$(basename "$a" .py)
    if [ "$FORCE" != "1" ] && [ -f "audio/${base}.wav" ] && [ -f "audio/${base}.srt" ]; then
        echo "Skip audio (sudah ada): audio/${base}.wav"
        continue
    fi
    echo "Rendering audio: $a"
    python3 "$a"
done

echo "=== [3/5] GABUNGKAN MASTER AUDIO (VO + AMBIENCE + SFX -> audio/audio.wav) ==="
ls "$PWD"/audio/audio_*.wav | sort | sed "s/^/file '/;s/$/'/" > audio/audio_list.txt
ffmpeg -y -f concat -safe 0 -i audio/audio_list.txt -c copy audio/audio.wav

echo "=== [4/5] BURN-IN SUBTITLE PER SCENE (ANTI-DRIFT) ==="
mkdir -p renders/subbed
for vid in renders/scene_*.mp4; do
    base=$(basename "$vid" .mp4)
    num=${base#scene_}
    srt="audio/audio_${num}.srt"
    if [ -f "$srt" ]; then
        ffmpeg -y -i "$vid" -vf "subtitles=${srt}:force_style='FontName=Montserrat,FontSize=9,PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,BorderStyle=1,Outline=1.5,Shadow=1,Alignment=2,MarginV=45'" -c:v libx264 -crf 20 -preset fast "renders/subbed/${base}.mp4"
    else
        cp "$vid" "renders/subbed/${base}.mp4"
    fi
done

echo "=== [5/5] JAHIT VIDEO FINAL + MASTER AUDIO ==="
mkdir -p final
ls "$PWD"/renders/subbed/scene_*.mp4 | sort | sed "s/^/file '/;s/$/'/" > renders/subbed/list.txt
ffmpeg -y -f concat -safe 0 -i renders/subbed/list.txt -c copy renders/video_merged.mp4

ffmpeg -y -i renders/video_merged.mp4 -i audio/audio.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k final/video_tanpa_bgm.mp4

echo "SELESAI! Master audio: audio/audio.wav | Video siap selip BGM: final/video_tanpa_bgm.mp4"

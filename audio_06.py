# scenes/audio_06.py
import os
import sys

SCENE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(SCENE_DIR)
sys.path.insert(0, os.path.join(PROJECT_DIR, "core"))
import audio_engine as ae

SCENE_DURATION = 8
VO_TEXT = "He kneels facing the window. Facing nothing. Three hundred million years of silence."

AUDIO_CUES = [
    {"query": "deep silence room tone", "time": 0.0, "duration": 8.0, "volume": 0.25,
     "fallbacks": ["quiet room tone", "empty room ambience"]},
    {"query": "slow human breathing", "time": 2.0, "duration": 5.0, "volume": 0.30,
     "fallbacks": ["calm breathing", "breathing slow"]},
    {"query": "rising low drone", "time": 6.0, "duration": 2.0, "volume": 0.40,
     "fallbacks": ["dark riser drone", "low tension rise"]},
]

OUTPUT_WAV = os.path.join(PROJECT_DIR, "audio", "audio_06.wav")
CACHE_DIR = os.path.join(PROJECT_DIR, "audio", "_cache")

if __name__ == "__main__":
    ae.build_scene_audio(
        scene_duration=SCENE_DURATION,
        vo_text=VO_TEXT,
        cues=AUDIO_CUES,
        output_wav=OUTPUT_WAV,
        voice="en-US-ChristopherNeural",
        rate="+5%",
        cache_dir=CACHE_DIR,
    )

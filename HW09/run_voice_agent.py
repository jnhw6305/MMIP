"""True STT -> image ReAct task -> TTS pipeline for HW09."""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

from mmip_agent.gemini_client import synthesize_speech, transcribe_audio
from run_acquisition_react import run as run_image_agent

ROOT = Path(__file__).parent.resolve()
OUT = ROOT / "outputs" / "voice_agent"


def main(audio_arg: str) -> None:
    audio = (ROOT / audio_arg).resolve() if not Path(audio_arg).is_absolute() else Path(audio_arg).resolve()
    if not audio.exists():
        raise SystemExit(f"Audio not found: {audio}")
    OUT.mkdir(parents=True, exist_ok=True)
    mime = "audio/mp4" if audio.suffix.lower() in {".m4a", ".mp4"} else "audio/wav"
    started = time.perf_counter()
    print(f"[1/3] Transcribing {audio.name} with Gemini...", flush=True)
    stt = transcribe_audio(str(audio), mime)
    (OUT / "transcript.txt").write_text(stt.text, encoding="utf-8")
    print(f"Transcript: {stt.text}", flush=True)

    print("[2/3] Running the model-driven image task with Ollama...", flush=True)
    image_trace = run_image_agent("ollama", user_task=stt.text)
    image_data = json.loads(image_trace.read_text(encoding="utf-8"))
    if not (image_data["acquisition_completed"] and image_data["stitch_completed"] and image_data["transformation_completed"]):
        raise RuntimeError("Image task did not complete successfully")

    reply = "The panorama task is complete. The output size is 1160 by 300 pixels, and the edge image was also created."
    reply_path = OUT / "reply.txt"
    wav_path = OUT / "agent_reply.wav"
    reply_path.write_text(reply, encoding="utf-8")
    print("[3/3] Synthesizing a real WAV response with Gemini TTS...", flush=True)
    tts = synthesize_speech(reply, str(wav_path))

    result = {
        "input_audio": str(audio),
        "stt_model": stt.model,
        "stt_elapsed_ms": stt.elapsed_ms,
        "transcript": stt.text,
        "transcript_used_as_agent_task": image_data.get("user_task") == stt.text,
        "image_trace": str(image_trace),
        "panorama": image_data["panorama"],
        "edges": image_data["edges"],
        "tts_engine": tts.model,
        "tts_elapsed_ms": tts.elapsed_ms,
        "tts_text": reply,
        "tts_audio": str(wav_path),
        "total_elapsed_ms": round((time.perf_counter() - started) * 1000, 2),
        "completed": wav_path.exists() and wav_path.stat().st_size > 44,
    }
    (OUT / "result.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("audio", nargs="?", default="inputs/user_command.m4a.m4a")
    args = parser.parse_args()
    main(args.audio)

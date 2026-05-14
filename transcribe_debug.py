import whisper
import sounddevice as sd
import numpy as np
import queue
import threading
import sys

print("Starting transcribe_debug.py", file=sys.stderr, flush=True)

# Settings
MODEL_SIZE = "medium"   # Options: tiny, base, small, medium, large
SAMPLE_RATE = 16000
CHUNK_SECONDS = 5     # Transcribes every N seconds

print("Loading model...", file=sys.stderr, flush=True)
model = whisper.load_model(MODEL_SIZE)
print("Model loaded", file=sys.stderr, flush=True)

audio_queue = queue.Queue()

def audio_callback(indata, frames, time, status):
    print(f"Audio received: {len(indata)} frames", file=sys.stderr, flush=True)
    if status:
        print(f"Audio status: {status}", file=sys.stderr, flush=True)
    audio_queue.put(indata.copy())

def transcribe_loop():
    print("Listening... (Ctrl+C to stop)\n")
    sys.stderr.write("Transcribe loop started\n")
    sys.stderr.flush()
    buffer = np.empty((0, 1), dtype=np.float32)
    chunk_size = SAMPLE_RATE * CHUNK_SECONDS

    while True:
        data = audio_queue.get()
        buffer = np.concatenate([buffer, data])

        if len(buffer) >= chunk_size:
            audio_chunk = buffer[:chunk_size].flatten()
            buffer = buffer[chunk_size:]
            result = model.transcribe(audio_chunk, fp16=False)
            text = result["text"].strip()
            if text:
                print(text)

print("Starting audio stream...", file=sys.stderr, flush=True)
try:
    with sd.InputStream(samplerate=SAMPLE_RATE, channels=1, callback=audio_callback):
        print("Audio stream active", file=sys.stderr, flush=True)
        transcribe_loop()
except Exception as e:
    print(f"Error: {e}", file=sys.stderr)
    import traceback
    traceback.print_exc()

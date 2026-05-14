import whisper
import sounddevice as sd
import numpy as np
import queue
import threading
import sys

# Settings
MODEL_SIZE = "medium"   # Options: tiny, base, small, medium, large
SAMPLE_RATE = 16000
CHUNK_SECONDS = 30     # Transcribes every N seconds

audio_queue = queue.Queue()
stop_event = threading.Event()


def audio_callback(indata, frames, time, status):
    audio_queue.put(indata.copy())


def transcribe_loop():
    print("Listening... (press Enter to stop)\n")
    buffer = np.empty((0, 1), dtype=np.float32)
    chunk_size = SAMPLE_RATE * CHUNK_SECONDS

    while not stop_event.is_set():
        try:
            data = audio_queue.get(timeout=0.1)
        except queue.Empty:
            continue

        buffer = np.concatenate([buffer, data])

        if len(buffer) >= chunk_size:
            audio_chunk = buffer[:chunk_size].flatten()
            buffer = buffer[chunk_size:]
            result = model.transcribe(audio_chunk, fp16=False)
            text = result["text"].strip()
            if text:
                print(text)


def wait_for_stop():
    input("Press Enter at any time to stop listening...\n")
    stop_event.set()


if __name__ == "__main__":
    print("Loading whisper model (this may take a minute on first run)...", flush=True)
    sys.stdout.flush()
    model = whisper.load_model(MODEL_SIZE)
    print("Model loaded successfully!", flush=True)

    stopper_thread = threading.Thread(target=wait_for_stop, daemon=True)
    stopper_thread.start()

    with sd.InputStream(samplerate=SAMPLE_RATE, channels=1, callback=audio_callback):
        transcribe_loop()
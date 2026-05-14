import threading
import queue
from datetime import datetime, date
from typing import Callable, Optional

import numpy as np
import sounddevice as sd
import whisper

MODEL_SIZE = "base"
SAMPLE_RATE = 16000
MIN_CHUNK_SECONDS = 2
MAX_CHUNK_SECONDS = 30
SILENCE_THRESHOLD = 0.008
SILENCE_HOLD_SECONDS = 2

class TranscriptionService:
    def __init__(self, on_transcript: Callable[[date, datetime, str], None]):
        self.on_transcript = on_transcript
        self._audio_queue: queue.Queue[np.ndarray] = queue.Queue()
        self._stop_event = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self._stream: Optional[sd.InputStream] = None
        self._model = whisper.load_model(MODEL_SIZE)
        self._flush_on_stop = False

    def _audio_callback(self, indata, frames, time, status):
        self._audio_queue.put(indata.copy())

    def start(self):
        if self._thread and self._thread.is_alive():
            return

        self._stop_event.clear()
        self._flush_on_stop = False
        self._stream = sd.InputStream(
            samplerate=SAMPLE_RATE, channels=1, callback=self._audio_callback
        )
        self._stream.start()

        self._thread = threading.Thread(target=self._run_loop, daemon=True)
        self._thread.start()

    def stop(self, flush_final: bool = False):
        self._flush_on_stop = flush_final
        self._stop_event.set()
        if self._stream:
            self._stream.stop()
            self._stream.close()
            self._stream = None
        if self._thread and self._thread.is_alive():
            self._thread.join()
        self._thread = None

    def _run_loop(self):
        buffer = np.empty((0, 1), dtype=np.float32)
        min_chunk_size = SAMPLE_RATE * MIN_CHUNK_SECONDS
        max_chunk_size = SAMPLE_RATE * MAX_CHUNK_SECONDS
        silence_hold_samples = SAMPLE_RATE * SILENCE_HOLD_SECONDS
        silence_samples = 0

        while True:
            try:
                data = self._audio_queue.get(timeout=0.1)
            except queue.Empty:
                if self._stop_event.is_set():
                    break
                continue

            buffer = np.concatenate([buffer, data])
            rms = float(np.sqrt(np.mean(np.square(data))))
            if rms < SILENCE_THRESHOLD:
                silence_samples += len(data)
            else:
                silence_samples = 0

            should_flush_on_silence = (
                len(buffer) >= min_chunk_size and silence_samples >= silence_hold_samples
            )
            should_flush_on_max = len(buffer) >= max_chunk_size

            if should_flush_on_silence or should_flush_on_max:
                audio_chunk = buffer.flatten()
                buffer = np.empty((0, 1), dtype=np.float32)
                silence_samples = 0
                result = self._model.transcribe(audio_chunk, fp16=False)
                text = result["text"].strip()
                if text:
                    now = datetime.now()
                    self.on_transcript(now.date(), now, text)

        if self._flush_on_stop and len(buffer) > 0:
            audio_chunk = buffer.flatten()
            result = self._model.transcribe(audio_chunk, fp16=False)
            text = result["text"].strip()
            if text:
                now = datetime.now()
                self.on_transcript(now.date(), now, text)


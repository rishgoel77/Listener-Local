***

# Local Whisper Transcription Service

This project provides a fully local transcription service powered by OpenAI’s Whisper model. All audio processing happens directly on your laptop—**no data ever leaves your machine**.

## Features

*   **Local Whisper Installation**  
    Run high‑quality speech‑to‑text transcription entirely offline.

*   **Simple, Local UI**
    *   Transcribe audio logs organized per day
    *   Create ad‑hoc, one‑off transcription sessions

*   **AI Enhancements (Placeholders Included)**  
    Hooks are available for integrating AI APIs to generate:
    *   Summaries
    *   Action items

These integrations are optional and can be enabled later.

## Purpose

Ideal for users who want the convenience of automated transcription while maintaining complete control and privacy over their audio data.

## Installation & Setup

1. Install Python
Ensure Python 3.x is installed on your machine.

2. Create & Activate a Virtual Environment
    python -m venv venv
    source venv/bin/activate   # macOS/Linux
    venv\Scripts\activate      # Windows

3. Install Dependencies
    pip install -r req.txt

4. Run the App
    python ./app.py

5. Open the Local UI
    Visit the local link printed in your terminal (e.g., http://127.0.0.1:5000).

The web interface provides start/stop controls and lets you quickly copy generated transcriptions.

***

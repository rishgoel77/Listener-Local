***

# Local Whisper Transcription Service

Fully local, offline speech-to-text powered by OpenAI's Whisper (`base` model). All audio stays on your machine — nothing is sent to the cloud.

## Features

- **Daily log mode** — continuous recording, transcripts stored per day in a local SQLite database
- **Ad-hoc mode** — one-off session, transcript returned directly without being saved
- **Summary & action items** — stub hooks ready to wire up to any AI API
- No internet required after setup

## Setup

**1. Python virtual environment**
```bash
python -m venv venv
source venv/bin/activate   # macOS/Linux
venv\Scripts\activate      # Windows
```

**2. Install dependencies**
```bash
pip install -r req.txt
```

**3. Download the Whisper model**

The model is not bundled — download it once before running:
```bash
mkdir -p ~/.cache/whisper
curl -L "https://openaipublic.azureedge.net/main/whisper/models/ed3a0b6b1c0edf879ad9b11b1af5a0e6ab5db9205f891f668f8b0e6c6326e34e/base.pt" \
(optional for medium model: 'https://openaipublic.azureedge.net/main/whisper/models/d7440d1dc186f76616474e0ff0b3b6b879abc9d1a4926b7adfa41db2d497ab4f/medium.en.pt' )
  -o ~/.cache/whisper/base.pt
```

**4. Run**
```bash
python app.py
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000) in your browser.

***

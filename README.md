# 🎛️ Reel — AI Video Assistant & Meeting Intelligence

An end-to-end AI-powered video and audio meeting intelligence system that ingests YouTube videos or local recordings, generates accurate multilingual transcripts, synthesizes executive summaries, extracts key decisions and action items, and lets you interactively chat with your meetings using Retrieval-Augmented Generation (RAG).

---

## 1. Project Overview

Long video meetings, lectures, and webinars are time-consuming to rewatch and difficult to search. **Reel — AI Video Assistant** solves this by converting hours of video/audio into structured intelligence—generating concise executive summaries, actionable tasks, key decisions, and an interactive RAG-powered Q&A assistant with grounded citations.

---

## 2. Features

- **Multimodal Video/Audio Ingestion**: Accepts YouTube URLs or uploaded local audio/video files (`.mp4`, `.mp3`, `.wav`, `.m4a`, `.webm`, `.ogg`).
- **Dual-Engine Transcription**:
  - **Local Whisper** (`base`/`small`) for high-fidelity English transcription.
  - **Sarvam AI STT-Translate** for seamless Hindi & Hinglish code-switched speech translation to English.
- **Map-Reduce Summarization**: Hierarchically summarizes long transcripts without exceeding LLM context windows.
- **Structured Information Extraction**: Automatically extracts **Action Items**, **Key Decisions**, and **Open Questions**.
- **Interactive RAG Meeting Chat**: Semantic search over meeting transcript chunks using ChromaDB and Hugging Face embeddings to answer specific questions with zero hallucination.
- **Analog Studio Console UI**: A responsive Streamlit web interface styled like a warm vintage mixing desk with live VU meters and animated waveform visualizations.
- **Export Capabilities**: One-click download of structured meeting notes and transcripts in Markdown (`.md`).
- **CLI & Web Interfaces**: Run seamlessly either from the terminal (`main.py`) or via the interactive web console (`app.py`).

---

## 3. Tech Stack

| Component | Technology | Role & Justification |
| :--- | :--- | :--- |
| **Frontend / Web UI** | **Streamlit** | Rapid interactive web console with real-time session state management. |
| **Audio Processing** | **yt-dlp**, **pydub**, **static-ffmpeg** | Resilient YouTube extraction, 16kHz mono `.wav` normalization, and chunking. |
| **Speech-to-Text (STT)** | **OpenAI Whisper**, **Sarvam AI** | Local offline transcription (English) & cloud STT-translation (Hinglish/Hindi). |
| **LLM & Reasoning** | **Puter AI (`gpt-5.4-nano`)** | Transcript summarization, title generation, item extraction, and RAG Q&A. |
| **Vector Database** | **ChromaDB** | Local, embedded persistence layer for transcript chunk embeddings. |
| **Embeddings** | **HuggingFace (`all-MiniLM-L6-v2`)** | 384-dimensional dense semantic vectors with fast CPU inference. |
| **RAG Orchestration** | **LangChain Core & Runnables** | Declarative LCEL pipelines for document retrieval, formatting, and prompt piping. |
| **Environment & Config** | **python-dotenv** | Secure local API token and model configuration management. |

---

## 4. Architecture

```mermaid
flowchart TD
    subgraph Ingestion
        A[YouTube URL / Local Video / Audio] --> B[Audio Processor: yt-dlp + FFmpeg]
        B --> C[16kHz Mono WAV 10-min Chunks]
    end

    subgraph Speech_to_Text
        C -->|English| D[OpenAI Whisper Engine]
        C -->|Hinglish| E[Sarvam AI STT API 25s Slices]
        D --> F[Full Synchronized Transcript]
        E --> F
    end

    subgraph Intelligence_Pipeline
        F --> G[Puter AI: Session Title Generator]
        F --> H[Puter AI: Map-Reduce Summarizer]
        F --> I[Puter AI: Extractor: Action Items, Decisions, Questions]
        F --> J[Recursive Character Text Splitter]
    end

    subgraph RAG_Engine
        J --> K[Hugging Face Embeddings all-MiniLM-L6-v2]
        K --> L[(Chroma Vector Store)]
        M[User Question] --> N[Chroma Similarity Retriever k=4]
        L --> N
        N --> O[LangChain RAG Chain + Puter AI]
        O --> P[Grounded Answer]
    end

    subgraph Delivery
        G & H & I & P --> Q[Streamlit Web UI / CLI Console]
    end
```

---

## 5. Project Structure

```text
AI Video Assistant/
│
├── app.py                   # Streamlit web console application
├── main.py                  # CLI entry point for the assistant pipeline
├── puter_ai.py              # Custom LangChain ChatModel wrapper for Puter AI
├── test.py                  # Quick verification script for pipeline steps
├── requirment.txt           # Python package dependencies
├── .env                     # Local API keys and model configuration (git-ignored)
├── .gitignore               # Secrets, virtualenv, and build ignore rules
│
├── core/                    # Core intelligence and AI modules
│   ├── transcriber.py       # Whisper & Sarvam AI transcription engine
│   ├── summarizer.py        # Map-Reduce transcript summarizer & title generator
│   ├── extractor.py         # Action items, key decisions, & question extractor
│   ├── vector_store.py      # Chroma vector DB & Hugging Face embedding setup
│   └── rag_engine.py        # LangChain LCEL Q&A retrieval chain
│
├── utils/                   # Helper utilities
│   └── audio_processor.py   # yt-dlp downloader, FFmpeg converter, & audio chunker
│
├── downloads/               # Temporary workspace for audio chunks (git-ignored)
└── vector_db/               # ChromaDB persistence directory (git-ignored)
```

---

## 6. Installation & Setup

### Prerequisites
- **Python 3.10+**
- **Git**
- *(Optional)* A free [Puter](https://puter.com) account token and/or [Sarvam AI](https://www.sarvam.ai) API key for Hinglish support.

### 1. Clone Repository & Setup Virtual Environment
```powershell
git clone https://github.com/your-username/ai-video-assistant.git
cd "ai-video-assistant"

python -m venv .venv
# On Windows PowerShell:
.venv\Scripts\Activate.ps1
# On Linux / macOS:
# source .venv/bin/activate
```

### 2. Install Dependencies
```powershell
pip install -r requirment.txt
```

### 3. Configure Environment Variables
Create a `.env` file in the root directory:
```env
# Puter AI Token (for LLM reasoning & summarization)
PUTER_AUTH_TOKEN=your_puter_auth_token_here

# Sarvam AI (Optional: for Hinglish / Hindi transcription)
SARVAM_API_KEY=your_sarvam_api_key_here
SARVAM_STT_MODEL=saaras:v2

# Whisper Local Model ('tiny', 'base', 'small', 'medium')
WHISPER_MODEL=base
```

---

## 7. Usage

### Web Console (Streamlit)
Launch the interactive web UI:
```powershell
streamlit run app.py
```
1. Open `http://localhost:8501` in your browser.
2. Select your input mode: **URL or Path** or **File Upload**.
3. Choose the audio language (**english** or **hinglish**).
4. Click **▶ Analyse**.
5. View the generated Title, Summary, Action Items, and Full Transcript.
6. Use the **Chat with your Meeting** section to ask specific questions (supports pressing `Enter`).
7. Click **📥 Download Meeting Notes** to save a local Markdown report.

### CLI Pipeline
Run directly in your terminal:
```powershell
python main.py
```

---

## 8. Screenshots & Console Demo

### Studio Console Web UI
```text
+-------------------------------------------------------------------------+
| [● REC 6/6] — Pipeline Complete                                        |
| 🎛️ REEL: AI Video Assistant                                             |
| ||||||||||||||||||||||||||||||||||||||||||||||||||||||||||||||||||||||| |
+------------------------------------+------------------------------------+
| 📌 Session Title                   | 📋 Executive Summary               |
| The Future of Agentic AI & RAG     | Key insights on models, pipelines  |
+------------------------------------+------------------------------------+
| ✅ Action Items                    | 🔑 Key Decisions                   |
| • Alex to deliver benchmarks by Fri| • Migrate vector store to ChromaDB |
+------------------------------------+------------------------------------+
| 💬 Chat with Meeting: "What is the deadline?"                           |
| 🤖 Assistant: The deadline announced by Alex is next Friday.            |
+-------------------------------------------------------------------------+
```

---

## 9. API Documentation & Interfaces

### Core Pipeline Functions

#### `process_input(source: str) -> list[str]`
- **Input**: YouTube URL or local file path string.
- **Output**: List of chunked 16kHz mono `.wav` filepaths (max 10 mins each).

#### `transcribe_all(chunks: list[str], language: str = "english") -> str`
- **Input**: List of audio chunk paths, language flag (`"english"` or `"hinglish"`).
- **Behavior**: Uses local Whisper for English or auto-slices into 25s pieces for Sarvam STT-Translate for Hinglish.
- **Output**: Full unified meeting transcript string.

#### `summarize(transcript: str) -> str`
- **Input**: Transcript text.
- **Behavior**: Dynamically executes single-pass or Map-Reduce summarization using Puter AI.

#### `build_rag_chain(transcript: str) -> Runnable`
- **Input**: Transcript text.
- **Behavior**: Chunks text, creates Chroma vector embeddings, and returns a runnable LangChain Q&A pipeline.

---

## 10. Engineering Decisions & Trade-offs

1. **Self-Contained FFmpeg (`static-ffmpeg`)**:
   - *Problem*: Traditional `ffmpeg` requires users to manually install binaries and update system PATH.
   - *Decision*: Integrated `static-ffmpeg` to automatically expose bundled `ffmpeg` and `ffprobe` binaries to Python's runtime environment on any OS without manual setup.
2. **Dual-Engine Transcription**:
   - *Problem*: Whisper struggles with Indian accented code-mixed Hinglish speech, while Sarvam AI has strict 30-second payload limits.
   - *Decision*: Route English to local Whisper (`base`) for unlimited audio length and zero cloud API cost. Route Hinglish to Sarvam AI with automated 25-second audio chunking and stitching.
3. **Map-Reduce Transcript Processing**:
   - *Problem*: Meeting transcripts can easily exceed standard LLM context windows (e.g. a 1-hour meeting is ~9,000 words).
   - *Decision*: Implemented recursive chunk splitting (`chunk_size=3000`, `chunk_overlap=200`) with Map-Reduce summarization so arbitrary-length transcripts can be synthesized reliably.
4. **Local ChromaDB + HuggingFace Embeddings**:
   - *Problem*: External vector databases (Pinecone, Qdrant Cloud) require external network latency and accounts.
   - *Decision*: Used embedded ChromaDB with local `sentence-transformers/all-MiniLM-L6-v2` embeddings for zero-cost, private, offline-capable semantic retrieval.

---

## 11. Testing

Run the end-to-end verification script:
```powershell
python test.py
```

Test individual components:
```powershell
# Test RAG retrieval and vector store
python -c "from core.rag_engine import build_rag_chain, ask_question; chain = build_rag_chain('Meeting transcript test'); print(ask_question(chain, 'What is this?'))"

# Test syntax compilation
python -m py_compile app.py main.py core/*.py utils/*.py
```

---

## 12. Limitations & Future Improvements

### Current Limitations
- **YouTube Client Bot Protections**: Certain YouTube videos require fresh `PO-Tokens` or cookies due to YouTube's strict SABR experiments.
- **Local Whisper CPU Speed**: Transcribing long recordings on low-end CPUs without CUDA GPU acceleration can take several minutes.

### Roadmap
- [ ] **Speaker Diarization**: Integrate PyAnnote.audio to identify and label individual speakers (`Speaker 1:`, `Speaker 2:`).
- [ ] **Automated Chaptering**: Generate timestamped chapter markers and key topic transitions.
- [ ] **Multi-Format Export**: Add one-click PDF, DOCX, and Notion export integrations.
- [ ] **Whisper.cpp / GPU Acceleration**: Add option to toggle fast local GPU inference via `faster-whisper`.

---

## 📄 License
Distributed under the MIT License. See `LICENSE` for details.

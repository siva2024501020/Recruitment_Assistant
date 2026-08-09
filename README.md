# 🤖 AI Recruitment Assistant

An AI-powered recruitment tool built with **Streamlit** and **Ollama (LLaMA 3.2)** that helps evaluate candidates through resume analysis and voice interview assessment.

---

## ✨ Features

- 📄 **Resume vs JD Matching** — Upload a resume and job description to get instant AI-scored analysis
- 🎙️ **Voice Interview Recording** — Record candidate's spoken answers directly in the browser
- 🧠 **Interview Transcription** — Powered by OpenAI Whisper for accurate speech-to-text
- 📊 **AI Scoring** — Technical, Communication, and Fitment scores out of 10
- 📝 **Final Hiring Report** — Combined summary with key strengths and concerns

---

## 🗂️ Project Structure

```
recruitment_assistant/
├── app.py                        # Main Streamlit app
├── services/
│   ├── matcher.py                # Resume vs JD pre-evaluation
│   ├── interview_analyzer.py     # Interview transcript analysis
│   └── final_summarizer.py       # Final hiring recommendation
└── utils/
    ├── pdf_parser.py             # PDF text extraction
    ├── audio_recorder.py         # Browser mic recording
    ├── speech_to_text.py         # Whisper transcription
    └── llm_client.py             # Ollama LLM calls + JSON parsing
```

---

## 🔄 Workflow

```
Stage 1 — Pre Evaluation
  Upload Resume + Job Description → AI scores Technical, Communication & Fitment → Suggested Interview Questions

Stage 2 — Post Evaluation
  Record Voice Interview → Whisper Transcription → AI scores Answer Quality, Communication & Technical Depth

Stage 3 — Final Summary
  Combines both evaluations → Final Hiring Recommendation with Key Strengths & Concerns
```

---

## 🛠️ Tech Stack

| Tool | Purpose |
|------|---------|
| [Streamlit](https://streamlit.io/) | Web UI |
| [Ollama](https://ollama.com/) + LLaMA 3.2 3B | Local LLM for analysis |
| [OpenAI Whisper](https://github.com/openai/whisper) | Speech-to-text transcription |
| [PyMuPDF / pdfplumber](https://pymupdf.readthedocs.io/) | PDF text extraction |
| [audio-recorder-streamlit](https://github.com/nicedavid98/audio-recorder-streamlit) | In-browser mic recording |

---

## ⚙️ Setup & Installation

### 1. Clone the repository
```bash
git clone https://github.com/siva2024501020/Recruitment_Assistant.git
cd Recruitment_Assistant
```

### 2. Install dependencies
```bash
pip install -r requirements.txt
```

### 3. Install and start Ollama
```bash
# Install Ollama from https://ollama.com/
ollama pull llama3.2:3b
ollama serve
```

### 4. Run the app
```bash
streamlit run app.py
```

---

## 📋 Requirements

- Python 3.10+
- Ollama running locally
- Microphone access (for voice interview recording)

---

## 📌 Notes

- The LLM runs **fully locally** via Ollama — no data is sent to external servers
- Audio is never saved to disk — it lives only in the browser session
- To switch LLM models, change the `MODEL` variable in `utils/llm_client.py`





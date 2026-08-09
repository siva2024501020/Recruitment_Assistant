from faster_whisper import WhisperModel
import tempfile
import os
import wave
import numpy as np

# Initialize globally so we don't load the model on every function call.
# "small.en" is highly accurate. int8 compute on CPU is extremely fast.
_model = None
def get_model():
    global _model
    if _model is None:
        print("Loading faster-whisper model (small.en) on CPU...")
        _model = WhisperModel("small.en", device="cpu", compute_type="int8")
    return _model

def transcribe_audio(audio_bytes: bytes) -> str: 
    """
    Transcribes audio bytes to text using Whisper.

    Reads the WAV file with Python's built-in 'wave' module and passes
    a numpy float32 array directly to Whisper — this completely bypasses
    Whisper's internal ffmpeg dependency (fixes FileNotFoundError on Windows).

    Whisper requires audio at 16 000 Hz mono float32.
    We handle conversion and resampling here in pure Python / numpy.
    """
    # ── 1. Save bytes to a temp WAV file ────────────────────────────────────
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
        tmp.write(audio_bytes)
        tmp_path = tmp.name

    try:
        # ── 2. Read WAV with built-in wave module (no ffmpeg needed) ─────────
        with wave.open(tmp_path, "rb") as wf:
            n_channels = wf.getnchannels()
            sampwidth  = wf.getsampwidth()   # bytes per sample: 1, 2, or 4
            framerate  = wf.getframerate()
            frames     = wf.readframes(wf.getnframes())

        # ── 3. Convert raw bytes → float32 numpy array ───────────────────────
        dtype_map = {1: np.uint8, 2: np.int16, 4: np.int32}
        dtype  = dtype_map.get(sampwidth, np.int16)
        audio  = np.frombuffer(frames, dtype=dtype).astype(np.float32)

        # Normalise to [-1.0, 1.0]
        if sampwidth == 1:
            # uint8 is unsigned (0–255), centred at 128
            audio = (audio - 128.0) / 128.0
        else:
            audio = audio / float(2 ** (8 * sampwidth - 1))

        # ── 4. Stereo → mono ─────────────────────────────────────────────────
        if n_channels > 1:
            audio = audio.reshape(-1, n_channels).mean(axis=1)

        # ── 5. Resample to 16 000 Hz if needed ──────────────────────────────
        whisper_sr = 16_000
        if framerate != whisper_sr:
            new_length = int(len(audio) * whisper_sr / framerate)
            audio = np.interp(
                np.linspace(0, len(audio) - 1, new_length),
                np.arange(len(audio)),
                audio,
            ).astype(np.float32)

        # ── 6. Transcribe using Faster-Whisper ──────────────────────────────
        model = get_model()

        segments, info = model.transcribe(
            audio,
            beam_size=5,                     # High accuracy decoding
            language="en",
            condition_on_previous_text=False, # Prevents hallucination chaining
            temperature=0.0,                  # Greedy decoding — no random sampling hallucinations
            compression_ratio_threshold=2.0,  # Rejects repetitive/looping hallucinated output
            log_prob_threshold=-0.8,          # Rejects low-confidence segments

            # VAD: aggressively ignore silence & background noise
            vad_filter=True,
            vad_parameters=dict(
                min_silence_duration_ms=300,   # Gap needed to split speech segments
                speech_pad_ms=200,             # Small padding around detected speech
                threshold=0.45,                # Confidence needed to classify audio as speech
            ),
        )

        # ── 7. Filter out silent / hallucinated segments ─────────────────────
        # no_speech_prob is Whisper's own confidence that a segment contains NO speech.
        # Segments above 0.6 are almost certainly silence or noise — discard them.
        NO_SPEECH_THRESHOLD = 0.6
        good_segments = [
            seg.text
            for seg in segments
            if seg.no_speech_prob < NO_SPEECH_THRESHOLD
        ]

        final_text = " ".join(good_segments)

    finally:
        os.remove(tmp_path)   # clean up temp file

    return final_text.strip()


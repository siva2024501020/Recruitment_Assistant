from audio_recorder_streamlit import audio_recorder

def record_audio():
    """
    Shows a mic button in the UI.
    Returns audio bytes if recorded, else None.

    pause_threshold=86400  → 24 hours: recording NEVER auto-stops on silence.
                              Only stops when user clicks the mic button again.
    energy_threshold=0.01  → Very low threshold so near-silence is not
                              mistaken for an end-of-speech signal.
    """
    audio_bytes = audio_recorder(
        text="Click to Record",                  
        recording_color="#ef4444",
        neutral_color="#4f46e5",
        icon_size="3x",
        pause_threshold=86400,    # disables auto-stop on silence
        energy_threshold=0.01,    # even quoet sound is considered as speech and avoids stopping due to silence 
    )
    return audio_bytes

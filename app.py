import streamlit as st
import base64
from utils.pdf_parser import extract_text_from_pdf
from services.matcher import match_resume
from utils.audio_recorder import record_audio
from utils.speech_to_text import transcribe_audio
from services.interview_analyzer import analyze_interview
from services.final_summarizer import generate_final_summary

# ── Page config (MUST be first Streamlit call) ─────────────────────────────────
st.set_page_config(
    page_title="AI Recruitment Assistant",
    page_icon="🤖",
    layout="wide",
)

# ── Stage stored in session state ──────────────────────────────────────────────
if "stage" not in st.session_state:
    st.session_state["stage"] = "pre"

# ── Custom CSS ────────────────────────────────────────────────────────────────
st.markdown("""
<style>
    /* Overall background */
    .stApp { background-color: #0f172a; color: #e2e8f0; }

    /* Remove default padding on wide layout */
    .block-container { padding-top: 2rem !important; padding-bottom: 2rem !important; }

    /* Top title */
    h1 { color: #7c3aed !important; font-family: 'Segoe UI', sans-serif; }

    /* Score card */
    .score-card {
        background: linear-gradient(135deg, #1e293b, #1a1f35);
        border: 1px solid #334155;
        border-radius: 16px;
        padding: 20px 24px;
        margin-bottom: 18px;
        box-shadow: 0 4px 20px rgba(0,0,0,0.3);
    }
    .score-label {
        font-size: 14px;
        font-weight: 600;
        color: #94a3b8;
        text-transform: uppercase;
        letter-spacing: 0.08em;
        margin-bottom: 6px;
    }
    .score-value {
        font-size: 40px;
        font-weight: 800;
        line-height: 1;
        margin-bottom: 10px;
    }
    .score-bar-bg {
        background: #1e293b;
        border-radius: 99px;
        height: 10px;
        overflow: hidden;
        border: 1px solid #334155;
    }
    .score-bar-fill {
        height: 100%;
        border-radius: 99px;
        transition: width 0.6s ease;
    }

    /* Summary box */
    .summary-box {
        background: #1e293b;
        border-left: 4px solid #7c3aed;
        border-radius: 10px;
        padding: 16px 20px;
        font-size: 15px;
        line-height: 1.7;
        color: #cbd5e1;
        margin-bottom: 18px;
    }

    /* Question item */
    .question-item {
        background: #1e293b;
        border: 1px solid #334155;
        border-radius: 10px;
        padding: 12px 16px;
        margin-bottom: 10px;
        font-size: 15px;
        color: #e2e8f0;
        display: flex;
        gap: 12px;
        align-items: flex-start;
    }
    .q-num {
        background: #7c3aed;
        color: white;
        border-radius: 50%;
        width: 26px;
        height: 26px;
        min-width: 26px;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 13px;
        font-weight: 700;
    }

    /* Section headers */
    .section-header {
        font-size: 18px;
        font-weight: 700;
        color: #a78bfa;
        margin: 28px 0 14px 0;
        border-bottom: 1px solid #334155;
        padding-bottom: 6px;
    }

    /* Upload / text area labels */
    label { color: #94a3b8 !important; }

    /* Primary button */
    .stButton > button {
        background: linear-gradient(135deg, #7c3aed, #4f46e5);
        color: white;
        border: none;
        border-radius: 10px;
        padding: 12px 32px;
        font-size: 16px;
        font-weight: 600;
        width: 100%;
        cursor: pointer;
        transition: opacity 0.2s;
    }
    .stButton > button:hover { opacity: 0.88; }

    /* Browse Files button */
    button[kind="secondary"],
    [data-testid="baseButton-secondary"],
    [data-testid="stFileUploaderDropzone"] button,
    [data-testid="stFileUploader"] button {
        background: linear-gradient(135deg, #0ea5e9, #6366f1) !important;
        color: white !important;
        border: none !important;
        border-radius: 8px !important;
        font-weight: 600 !important;
    }

    /* Dropzone background + border */
    [data-testid="stFileUploaderDropzone"] {
        background: #1e293b !important;
        border: 2px dashed #4f46e5 !important;
        border-radius: 12px !important;
    }

    /* "Drag and drop file here" main text */
    [data-testid="stFileUploaderDropzoneInstructions"] span,
    [data-testid="stFileUploaderDropzoneInstructions"] div,
    [data-testid="stFileUploaderDropzoneInstructions"] p {
        color: #e2e8f0 !important;
        font-size: 14px !important;
        font-weight: 600 !important;
    }

    /* "Limit • File types" small text below */
    [data-testid="stFileUploaderDropzone"] small,
    [data-testid="stFileUploaderDropzoneInstructions"] small {
        color: #a78bfa !important;
        font-size: 12px !important;
        font-weight: 500 !important;
    }

    /* Nav left panel background */
    .nav-panel {
        background: linear-gradient(180deg, #13072e 0%, #1a0a3d 60%, #0f172a 100%);
        border-radius: 16px;
        padding: 20px 12px;
        border: 1px solid #2e1065;
        min-height: 80vh;
    }

    /* Hide sidebar */
    [data-testid="stSidebar"] { display: none !important; }
    [data-testid="stSidebarCollapseButton"] { display: none !important; }

    /* Nav column buttons styled as cards */
    div[data-testid="stVerticalBlock"] div[data-testid="stButton"].nav-btn > button {
        background: transparent !important;
        border: 1.5px solid #1e293b !important;
        border-radius: 12px !important;
        color: #64748b !important;
        font-size: 13px !important;
        font-weight: 500 !important;
        padding: 12px 14px !important;
        text-align: left !important;
        transition: all 0.2s !important;
    }

    /* ── Uploaded file row (name + size shown after upload) ── */
    /* Card container */
    [data-testid="stFileUploaderFile"] {
        background: #1e293b !important;
        border: 1px solid #4f46e5 !important;
        border-radius: 10px !important;
        padding: 10px 14px !important;
        margin-top: 8px !important;
    }
    /* File name text */
    [data-testid="stFileUploaderFileName"],
    [data-testid="stFileUploaderFile"] span {
        color: #f1f5f9 !important;
        font-weight: 600 !important;
        font-size: 14px !important;
    }
    /* File size text */
    [data-testid="stFileUploaderFile"] small,
    [data-testid="stFileUploaderFileData"] small {
        color: #a78bfa !important;
        font-size: 12px !important;
        font-weight: 500 !important;
    }
    /* File icon colour */
    [data-testid="stFileUploaderFile"] svg {
        color: #22c55e !important;
        fill: #22c55e !important;
    }
    /* Delete (✕) button next to file name */
    [data-testid="stFileUploaderDeleteBtn"] button,
    [data-testid="stFileUploaderFile"] button {
        background: transparent !important;
        color: #f87171 !important;
        border: 1px solid #f8717140 !important;
        border-radius: 6px !important;
        box-shadow: none !important;
    }
</style>
""", unsafe_allow_html=True)


# ── Helper functions ─────────────────────────────────────────────────────────
def score_color(score: float) -> str:
    score = int(score or 0)          # guard against None from LLM
    if score >= 8:   return "#22c55e"
    elif score >= 5: return "#f59e0b"
    else:            return "#ef4444"

def score_label(score: float) -> str:
    score = int(score or 0)          # guard against None from LLM
    if score >= 8:   return "Excellent"
    elif score >= 5: return "Good"
    else:            return "Needs Improvement"

def render_score_card(label: str, score: float, icon: str):
    score = int(score or 0)          # guard against None from LLM
    color = score_color(score)
    pct   = int((score / 10) * 100)
    st.markdown(f"""
    <div class="score-card">
        <div class="score-label">{icon}&nbsp; {label}</div>
        <div class="score-value" style="color:{color};">
            {score}<span style="font-size:20px;color:#64748b;">/10</span>
        </div>
        <div style="font-size:13px;color:{color};margin-bottom:8px;font-weight:600;">
            {score_label(score)}
        </div>
        <div class="score-bar-bg">
            <div class="score-bar-fill"
                 style="width:{pct}%;
                        background:linear-gradient(90deg,{color}99,{color});"></div>
        </div>
    </div>
    """, unsafe_allow_html=True)


# ── Two-column layout: [nav | content] ───────────────────────────────────────
nav_col, content_col = st.columns([1, 4], gap="large")

# ── LEFT: Nav boxes ───────────────────────────────────────────────────────────
with nav_col:
    # Push buttons to vertical centre
    st.markdown("<div style='height:30vh'></div>", unsafe_allow_html=True)

    nav_items = [
        ("pre",   "📋", "Pre Evaluation"),
        ("post",  "🎙️", "Post Evaluation"),
        ("final", "📊", "Final Summary"),
    ]

    for stage_key, icon, label in nav_items:
        active = st.session_state["stage"] == stage_key

        if active:
            # Inject CSS that targets the NEXT button rendered
            st.markdown(f"""
            <style>
            div[data-testid="stButton"]:has(button[kind="secondary"][id="nav_{stage_key}"]) > button,
            div[data-testid="stButton"] > button[key="nav_{stage_key}"] {{
                background: linear-gradient(135deg,#7c3aed,#4f46e5) !important;
                border-color: #7c3aed !important;
                color: #ffffff !important;
                font-weight: 700 !important;
                box-shadow: 0 0 14px #7c3aed55 !important;
            }}
            </style>
            """, unsafe_allow_html=True)

        btn_label = f"{icon}  {label}"
        if st.button(btn_label, key=f"nav_{stage_key}", use_container_width=True):
            st.session_state["stage"] = stage_key
            st.rerun()

    st.markdown("<div style='height:20px'></div>", unsafe_allow_html=True)
    st.markdown("""
    <div style="text-align:center;">
        <div style="font-size:9px;color:#2e1065;letter-spacing:.06em;">
            v1.0 &nbsp;•&nbsp; Powered by Ollama
        </div>
    </div>
    """, unsafe_allow_html=True)

stage = st.session_state["stage"]

# ── RIGHT: Stage content ──────────────────────────────────────────────────────
with content_col:

    # ══════════════════════════════════════════════════════════════════════════
    # STAGE 1 — PRE EVALUATION
    # ══════════════════════════════════════════════════════════════════════════
    if stage == "pre":
        st.markdown("""
        <div style="padding-top:2.5rem;margin-bottom:0.5rem;">
            <h1 style="color:#7c3aed;font-family:'Segoe UI',sans-serif;
                       font-size:2.2rem;font-weight:800;margin-bottom:4px;">
                🤖 AI Recruitment Assistant
            </h1>
            <p style="color:#64748b;font-size:15px;margin-top:0;">
                Upload a résumé and paste a job description to get an instant AI-powered analysis.
            </p>
        </div>
        """, unsafe_allow_html=True)
        st.markdown("---")


        uploaded_file = st.file_uploader("📄 Upload Resume (PDF)", type=["pdf"])
        uploaded_jd = st.file_uploader("📋 Upload Job Description (PDF/TXT)", type=["pdf", "txt"])
            
        st.markdown("")

        if st.button("🔍 Analyze"):
            if uploaded_file and uploaded_jd:
                with st.spinner("Analysing résumé against job description…"):
                    resume_text = extract_text_from_pdf(uploaded_file)
                    
                    if uploaded_jd.type == "application/pdf" or uploaded_jd.name.lower().endswith(".pdf"):
                        jd_text = extract_text_from_pdf(uploaded_jd)
                    else:
                        jd_text = uploaded_jd.read().decode("utf-8", errors="ignore")
                        
                    result = match_resume(resume_text, jd_text)

                st.session_state["resume_text"]     = resume_text
                st.session_state["jd_text"]         = jd_text
                st.session_state["pre_eval_result"] = result
                st.rerun()
            else:
                st.warning("⚠️ Please upload a résumé **and** a job description document before analysing.")

        if "pre_eval_result" in st.session_state:
            result = st.session_state["pre_eval_result"]
            if result.get("_raw_llm_output"):
                st.error("⚠️ The AI returned a response that could not be parsed as JSON. "
                         "Scores are defaulted to 0. Expand below to see the raw output.")
                with st.expander("🔍 Raw LLM Output (for debugging)"):
                    st.code(result["_raw_llm_output"], language="text")

            st.markdown('<div class="section-header">📊 Scores</div>', unsafe_allow_html=True)
            col1, col2, col3 = st.columns(3)
            with col1:
                render_score_card("Technical Skills", result.get("technical_score", 0), "🛠️")
            with col2:
                render_score_card("Communication", result.get("communication_score", 0), "💬")
            with col3:
                render_score_card("Overall Fit", result.get("fitment_score", 0), "🎯")

            st.markdown('<div class="section-header">📝 Summary</div>', unsafe_allow_html=True)
            summary = result.get("summary", "No summary available.")
            st.markdown(f'<div class="summary-box">{summary}</div>', unsafe_allow_html=True)

            questions = result.get("technical_questions", [])
            if questions:
                st.markdown('<div class="section-header">❓ Suggested Interview Questions</div>',
                            unsafe_allow_html=True)
                for i, q in enumerate(questions, 1):
                    st.markdown(f"""
                    <div class="question-item">
                        <div class="q-num">{i}</div>
                        <div>{q}</div>
                    </div>
                    """, unsafe_allow_html=True)

            if not result.get("_raw_llm_output"):
                st.success("✅ Pre Evaluation complete! You can now go to Post Evaluation.")

    # ══════════════════════════════════════════════════════════════════════════
    # STAGE 2 — POST EVALUATION (Voice Interview)
    # ══════════════════════════════════════════════════════════════════════════
    elif stage == "post":
        st.markdown("# 🎙️ Post Evaluation — Voice Interview")
        st.markdown("<p style='color:#64748b;margin-top:-12px;'>Record the candidate's spoken answers and get an AI-powered interview analysis.</p>", unsafe_allow_html=True)
        st.markdown("---")

        if "jd_text" not in st.session_state:
            st.warning("⚠️ Please complete **Pre Evaluation** first before proceeding.")
        else:
            jd_text = st.session_state["jd_text"]

            if "is_recording" not in st.session_state:
                st.session_state["is_recording"] = False

            # STATE: IDLE
            if not st.session_state["is_recording"] and "recorded_audio" not in st.session_state:
                st.markdown('<div class="section-header">🎤 Step 1: Record Interview</div>', unsafe_allow_html=True)
                st.markdown("""
                <div style="background:#1e293b;border:1px solid #334155;border-radius:10px;
                            padding:14px 18px;margin-bottom:16px;color:#94a3b8;font-size:14px;line-height:1.8;">
                    Click <b>Start Recording</b> below, then use the <b>🎙 mic button</b> that appears to
                    capture audio. Click the mic again to stop. A live timer will show elapsed time.
                </div>
                """, unsafe_allow_html=True)
                if st.button("🔴 Start Recording", use_container_width=True):
                    st.session_state["is_recording"] = True
                    for k in ["transcript", "interview_result"]:
                        st.session_state.pop(k, None)
                    st.rerun()

            # STATE: RECORDING
            elif st.session_state["is_recording"]:
                import streamlit.components.v1 as components

                st.markdown('<div class="section-header">🔴 Recording in Progress</div>', unsafe_allow_html=True)

                components.html("""
                <div style="
                    background: linear-gradient(135deg,#1e1e3a,#1a1025);
                    border: 2px solid #ef4444;
                    border-radius: 14px;
                    padding: 22px 20px;
                    text-align: center;
                    font-family: 'Segoe UI', sans-serif;
                ">
                    <div style="display:flex;align-items:center;justify-content:center;gap:10px;margin-bottom:10px;">
                        <div id="dot" style="
                            width:13px;height:13px;background:#ef4444;border-radius:50%;
                            animation:pulse 1s ease-in-out infinite;
                        "></div>
                        <span style="color:#ef4444;font-size:14px;font-weight:700;letter-spacing:.06em;">
                            RECORDING IN PROGRESS
                        </span>
                    </div>
                    <div id="timer" style="
                        color:#ffffff;font-size:52px;font-weight:800;
                        letter-spacing:6px;font-variant-numeric:tabular-nums;
                    ">00:00</div>
                    <div style="color:#64748b;font-size:12px;margin-top:6px;">elapsed time</div>
                    <style>
                        @keyframes pulse {
                            0%,100%{ opacity:1; transform:scale(1);   }
                            50%    { opacity:.35; transform:scale(1.4); }
                        }
                    </style>
                    <script>
                    (function(){
                        var s = 0;
                        var el = document.getElementById('timer');
                        setInterval(function(){
                            s++;
                            var m = Math.floor(s / 60);
                            var sec = s % 60;
                            if(el) el.textContent =
                                (m < 10 ? '0'+m : m) + ':' + (sec < 10 ? '0'+sec : sec);
                        }, 1000);
                    })();
                    </script>
                </div>
                """, height=155)

                st.markdown("<div style='height:10px'></div>", unsafe_allow_html=True)
                st.info("👇 Click the 🎙 mic button to capture audio — click it again to stop.")

                new_audio = record_audio()

                if new_audio:
                    st.session_state["recorded_audio"] = new_audio
                    st.session_state["is_recording"]   = False
                    st.rerun()

                if st.button("✕ Cancel Recording", use_container_width=True):
                    st.session_state["is_recording"] = False
                    st.rerun()

            # STATE: DONE
            elif "recorded_audio" in st.session_state:
                audio_bytes = st.session_state["recorded_audio"]

                st.success("✅ Recording captured!")

                audio_b64 = base64.b64encode(audio_bytes).decode("utf-8")
                st.markdown(f"""
                <div style="background:#1e293b;border:1px solid #334155;border-radius:12px;padding:16px 20px;margin:12px 0;">
                    <p style="color:#a78bfa;font-weight:600;margin-bottom:10px;">🎧 Playback</p>
                    <audio id="interview-audio" controls style="width:100%;border-radius:8px;">
                        <source src="data:audio/wav;base64,{audio_b64}" type="audio/wav">
                    </audio>
                    <div style="margin-top:12px;display:flex;align-items:center;gap:12px;">
                        <span style="color:#94a3b8;font-size:13px;font-weight:600;">⏩ Playback Speed:</span>
                        <select id="speed-select"
                            onchange="document.getElementById('interview-audio').playbackRate=parseFloat(this.value)"
                            style="background:#0f172a;color:#e2e8f0;border:1px solid #4f46e5;border-radius:6px;
                                   padding:4px 10px;font-size:13px;cursor:pointer;">
                            <option value="0.5">0.5×</option>
                            <option value="0.75">0.75×</option>
                            <option value="1" selected>1× (Normal)</option>
                            <option value="1.25">1.25×</option>
                            <option value="1.5">1.5×</option>
                            <option value="2">2×</option>
                        </select>
                    </div>
                </div>
                """, unsafe_allow_html=True)

                col_dl, col_del = st.columns([1, 1])
                with col_dl:
                    st.download_button(
                        label="⬇️ Download Recording",
                        data=audio_bytes,
                        file_name="interview_recording.wav",
                        mime="audio/wav",
                        use_container_width=True
                    )
                with col_del:
                    if st.button("🗑️ Delete Recording", use_container_width=True):
                        del st.session_state["recorded_audio"]
                        st.session_state["is_recording"] = False
                        for k in ["transcript", "interview_result"]:
                            st.session_state.pop(k, None)
                        st.rerun()

                st.markdown('<div class="section-header">🔍 Step 2: Transcribe & Analyse</div>', unsafe_allow_html=True)

                if st.button("🔍 Transcribe & Analyse Interview", use_container_width=True):
                    with st.spinner("Transcribing audio with Whisper…"):
                        transcript = transcribe_audio(audio_bytes)
                    st.session_state["transcript"] = transcript

                    with st.spinner("Analysing interview answers…"):
                        interview_result = analyze_interview(jd_text, transcript)
                    st.session_state["interview_result"] = interview_result

                if "transcript" in st.session_state:
                    st.markdown('<div class="section-header">📝 Interview Transcript</div>', unsafe_allow_html=True)
                    st.text_area("Transcript", st.session_state["transcript"], height=200)

                if "interview_result" in st.session_state:
                    interview_result = st.session_state["interview_result"]

                    if interview_result.get("_raw_llm_output"):
                        st.error("⚠️ Interview analysis parsing failed.")
                        with st.expander("🔍 Raw LLM Output (for debugging)"):
                            st.code(interview_result["_raw_llm_output"], language="text")

                    st.markdown('<div class="section-header">📊 Interview Analysis Scores</div>', unsafe_allow_html=True)
                    col1, col2, col3 = st.columns(3)
                    with col1:
                        render_score_card("Answer Quality", interview_result.get("answer_quality_score", 0), "✅")
                    with col2:
                        render_score_card("Communication", interview_result.get("communication_score", 0), "💬")
                    with col3:
                        render_score_card("Technical Depth", interview_result.get("technical_depth_score", 0), "🧠")

                    st.markdown('<div class="section-header">🗒️ Overview</div>', unsafe_allow_html=True)
                    overview = interview_result.get("overview", "No overview available.")
                    st.markdown(f'<div class="summary-box">{overview}</div>', unsafe_allow_html=True)

                    strengths = interview_result.get("strengths", [])
                    if strengths:
                        st.markdown('<div class="section-header">💪 Strengths</div>', unsafe_allow_html=True)
                        for s in strengths:
                            st.markdown(f"<div class='summary-box' style='border-left-color:#22c55e;'>✅ {s}</div>", unsafe_allow_html=True)

                    areas = interview_result.get("areas_for_improvement", [])
                    if areas:
                        st.markdown('<div class="section-header">📈 Areas for Improvement</div>', unsafe_allow_html=True)
                        for a in areas:
                            st.markdown(f"<div class='summary-box' style='border-left-color:#f59e0b;'>⚠️ {a}</div>", unsafe_allow_html=True)

                    if not interview_result.get("_raw_llm_output"):
                        st.success("✅ Post Evaluation complete! You can now go to Final Summary.")

    # ══════════════════════════════════════════════════════════════════════════
    # STAGE 3 — FINAL SUMMARY
    # ══════════════════════════════════════════════════════════════════════════
    elif stage == "final":
        st.markdown("# 📊 Final Summary")
        st.markdown("<p style='color:#64748b;margin-top:-12px;'>A combined AI report based on the resume evaluation and the voice interview performance.</p>", unsafe_allow_html=True)
        st.markdown("---")

        missing = []
        if "pre_eval_result" not in st.session_state:
            missing.append("Pre Evaluation")
        if "interview_result" not in st.session_state:
            missing.append("Post Evaluation")

        if missing:
            st.warning(f"⚠️ Please complete the following stage(s) first: **{', '.join(missing)}**")
        else:
            if st.button("🚀 Generate Final Summary"):
                with st.spinner("Generating final hiring recommendation…"):
                    final = generate_final_summary(
                        st.session_state["pre_eval_result"],
                        st.session_state["interview_result"]
                    )
                st.session_state["final_result"] = final
                st.rerun()

            if "final_result" in st.session_state:
                final = st.session_state["final_result"]
                if final.get("_raw_llm_output"):
                    st.error("⚠️ Final summary parsing failed.")
                    with st.expander("🔍 Raw LLM Output (for debugging)"):
                        st.code(final["_raw_llm_output"], language="text")

                st.markdown('<div class="section-header">📝 Final Summary</div>', unsafe_allow_html=True)
                summary_text = final.get("final_summary", "No summary available.")
                st.markdown(f'<div class="summary-box">{summary_text}</div>', unsafe_allow_html=True)

                strengths = final.get("key_strengths", [])
                if strengths:
                    st.markdown('<div class="section-header">💪 Key Strengths</div>', unsafe_allow_html=True)
                    for s in strengths:
                        st.markdown(f"<div class='summary-box' style='border-left-color:#22c55e;'>✅ {s}</div>", unsafe_allow_html=True)

                concerns = final.get("key_concerns", [])
                if concerns:
                    st.markdown('<div class="section-header">⚠️ Key Concerns</div>', unsafe_allow_html=True)
                    for c in concerns:
                        st.markdown(f"<div class='summary-box' style='border-left-color:#ef4444;'>🔴 {c}</div>", unsafe_allow_html=True)

import ollama
import json
import re

# ── Model selection ───────────────────────────────────────────────────────────
# Switch this ONE line to change the model used across the entire app.
#   "llama3.2:3b"  → 2.0 GB, 3B params  — best speed/quality balance (~60-90s)
#   "phi3"         → 2.2 GB, 3.8B params — good quality but slow (3-5 min)
#   "mistral"      → 4.4 GB, 7B params   — best quality, very slow on CPU
#   "tinyllama"    → 637 MB, 1.1B params — too small, poor quality for this task
MODEL = "llama3.2:3b"

# ── Input truncation ──────────────────────────────────────────────────────────
# LLMs on CPU slow dramatically with long inputs. Truncating keeps prompts
# concise and cuts inference time by 50–70%.
MAX_RESUME_CHARS     = 2000
MAX_JD_CHARS         = 1500
MAX_TRANSCRIPT_CHARS = 2000

def _truncate(text: str, max_chars: int) -> str:
    """Trim text to max_chars, appending a marker if truncated."""
    text = text.strip()
    if len(text) <= max_chars:
        return text
    return text[:max_chars] + "\n[... truncated for brevity ...]"


# ── Robust JSON extractor ─────────────────────────────────────────────────────
# LLMs commonly wrap output in prose/markdown, or truncate the JSON.
# They also occasionally add // or /* */ comments which break standard JSON.
# We try 4 escalating strategies before giving up.

def strip_comments(text: str) -> str:
    """
    Removes // and /* ... */ comments from a string,
    but protects them if they appear inside double-quoted strings (like URLs).
    """
    pattern = r'("(?:\\.|[^\\"])*")|(\/\*.*?\*\/|\/\/[^\r\n]*)'
    def replacer(match):
        if match.group(1): return match.group(1)  # Return quoted string as-is
        return ""  # Remove comment
    return re.sub(pattern, replacer, text, flags=re.DOTALL)

def extract_json(text: str) -> dict:
    """
    Tries multiple strategies to extract a JSON object from raw LLM output:
      1. Direct parse (LLM returned clean JSON)
      2. Strip markdown code fences  (```json ... ``` or ``` ... ```)
      3. Balanced-brace scan  (outermost matching {...} in the text)
      4. Auto-close truncated JSON  (model sometimes cuts off mid-output)
    Raises json.JSONDecodeError if all strategies fail.
    """
    # Pre-process: remove comments (e.g., // some explanation)
    text = strip_comments(text)

    # Strategy 1: direct parse
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    # Strategy 2: strip markdown code fences
    stripped = re.sub(r"```(?:json)?\s*", "", text).replace("```", "").strip()
    try:
        return json.loads(stripped)
    except json.JSONDecodeError:
        pass

    # Strategy 3: find the outermost balanced {...} block
    start = text.find("{")
    if start != -1:
        depth = 0
        in_string = False
        escape = False
        for i, ch in enumerate(text[start:], start):
            if escape:
                escape = False
                continue
            if ch == "\\" and in_string:
                escape = True
                continue
            if ch == '"':
                in_string = not in_string
                continue
            if in_string:
                continue
            if ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    candidate = text[start: i + 1]
                    try:
                        return json.loads(candidate)
                    except json.JSONDecodeError:
                        break  # balanced but still invalid — fall through

    # Strategy 4: auto-close a truncated response
    m = re.search(r"\{[\s\S]*", text)
    if m:
        candidate = m.group().rstrip()
        candidate = re.sub(r",\s*$", "", candidate)   # remove trailing comma
        open_braces = candidate.count("{") - candidate.count("}")
        candidate += "}" * max(open_braces, 0)
        try:
            return json.loads(candidate)
        except json.JSONDecodeError:
            pass

    raise json.JSONDecodeError("No valid JSON found in LLM response", text, 0)


# ── LLM caller with retry ─────────────────────────────────────────────────────

def _call_with_retry(prompt: str, fallback: dict, max_retries: int = 1) -> dict:
    """
    Calls the configured LLM (MODEL) with the given prompt. On a JSON parse
    failure it retries up to `max_retries` times.
    Returns `fallback` only after all retries are exhausted.

    stream=True    : tokens arrive as generated — eliminates blank wait time.
    num_predict=512: caps max output tokens — our JSON is always small, so this
                     prevents rambling and reduces response time significantly.
    """
    current_prompt = prompt
    for attempt in range(max_retries + 1):
        raw_parts = []
        for chunk in ollama.generate(
            model=MODEL,
            prompt=current_prompt,
            stream=True,
            options={"num_predict": 512},  # cap output — JSON never needs more
        ):
            raw_parts.append(chunk["response"])
        raw = "".join(raw_parts)
        print(f"[LLM attempt {attempt + 1}] raw output:\n{raw}\n{'─'*60}")
        try:
            return extract_json(raw)
        except json.JSONDecodeError:
            if attempt < max_retries:
                current_prompt = (
                    "Your previous response was not valid JSON.\n"
                    "Respond with ONLY a valid JSON object — "
                    "no explanation, no markdown, no code fences.\n\n"
                    f"Your (invalid) previous response:\n{raw}\n\n"
                    f"Original task:\n{prompt}"
                )
                print(f"[LLM] parse failed — retrying (attempt {attempt + 2})…")
    print("[LLM] all retries exhausted — returning fallback.")
    return fallback


# ── Pre-Evaluation: resume vs JD ──────────────────────────────────────────────

def get_llm_analysis(resume_text: str, jd_text: str) -> dict:
    print("👉 Entered llm_client → get_llm_analysis")

    prompt = f"""You are a strict technical recruiter with 10+ years of experience screening candidates.
Your job is to give honest, conservative scores. Do NOT give high scores to be polite.
Base every score ONLY on clear evidence in the resume. If a skill is not explicitly mentioned, do not assume it exists.

SCORING RUBRIC (apply this to ALL three scores):
  0-2  : Completely missing required skills / no relevant experience
  3-4  : Has some basics but misses most key requirements
  5-6  : Partially meets requirements — some skills match, others are missing
  7-8  : Mostly meets requirements — minor gaps only
  9    : Nearly perfect match — almost all requirements clearly demonstrated
  10   : ONLY if the candidate meets 100% of ALL stated requirements with strong evidence.
         A score of 10 must be extremely rare. If in doubt, cap at 8.

SCORING RULES:
- technical_score: Score strictly based on matching hard skills, tools, and experience levels required by the JD.
- communication_score: Evaluate based on the clarity, grammar, and organization of the resume, PLUS explicit mentions of communication duties (presentations, documentation, client interaction). If the resume is poorly structured or unclear, score <= 5.
- fitment_score must reflect the OVERALL match percentage:
    Give 10 ONLY if every single requirement in the JD is explicitly covered in the resume.
    If ANY requirement is missing or unclear, cap fitment_score at 8 or lower.
- Be conservative. When uncertain, score lower, not higher.
- Do NOT inflate scores because the candidate seems "close enough".

OUTPUT RULES:
- Output ONLY a JSON object with double-quoted keys.
- No introductory text, no markdown, no code fences, no trailing explanation.
- All score values must be plain integers between 0 and 10.

Expected JSON:
{{
    "technical_score": <integer 0-10>,
    "communication_score": <integer 0-10>,
    "fitment_score": <integer 0-10>,
    "summary": "<2-3 sentence summary — mention specific gaps>",
    "technical_questions": ["<question1>", "<question2>", "<question3>"]
}}

RESUME:
{_truncate(resume_text, MAX_RESUME_CHARS)}

JOB DESCRIPTION:
{_truncate(jd_text, MAX_JD_CHARS)}"""

    fallback = {
        "technical_score": 0,
        "communication_score": 0,
        "fitment_score": 0,
        "summary": "Parsing failed — LLM did not return valid JSON.",
        "technical_questions": [],
    }
    parsed = _call_with_retry(prompt, fallback)
    # Use `or 0` instead of setdefault — setdefault won't overwrite an existing
    # None value (when the LLM returns null for a field).
    parsed["technical_score"]    = int(parsed.get("technical_score")    or 0)
    parsed["communication_score"]= int(parsed.get("communication_score") or 0)
    parsed["fitment_score"]      = int(parsed.get("fitment_score")      or 0)
    parsed["summary"]            = parsed.get("summary")            or ""
    parsed["technical_questions"]= parsed.get("technical_questions") or []

    # Hard cap: fitment_score of 10 means 100% match — only allow it if
    # technical_score is also near-perfect (>= 9). Otherwise cap fitment at 9.
    if parsed["fitment_score"] == 10 and parsed["technical_score"] < 9:
        parsed["fitment_score"] = 9
        print("[LLM] fitment_score capped from 10 → 9 (technical_score < 9)")

    print("Parsed pre-eval result:", parsed)
    return parsed


# ── Post-Evaluation: interview transcript analysis ────────────────────────────

def get_interview_analysis(jd_text: str, transcript: str) -> dict:
    print("👉 Entered llm_client → get_interview_analysis")

    prompt = f"""You are a seasoned technical interviewer with deep expertise in evaluating candidates for professional roles.
Analyze the spoken interview transcript critically. Judge answer quality based on clarity, depth, and relevance to the job.
Penalize vague or off-topic responses. Reward specific examples, structured thinking, and technical accuracy.
Be concise but honest in your assessment.

SCORING RULES:
- answer_quality_score: How relevant, specific, and structured the answers are to the assumed questions.
- communication_score: How clearly the candidate expresses their thoughts. Penalize incoherent sentences, excessive repetition, or extreme rambling.
- technical_depth_score: Evidence of actual knowledge vs surface-level buzzwords.

OUTPUT RULES (follow exactly):
- Output ONLY a JSON object with double-quoted keys.
- No introductory text, no markdown, no code fences, no trailing explanation.
- All score values must be plain integers between 0 and 10.

Expected JSON:
{{
    "answer_quality_score": <integer 0-10>,
    "communication_score": <integer 0-10>,
    "technical_depth_score": <integer 0-10>,
    "overview": "<2-3 sentence overview>",
    "strengths": ["<strength1>", "<strength2>"],
    "areas_for_improvement": ["<area1>", "<area2>"]
}}

JOB DESCRIPTION:
{_truncate(jd_text, MAX_JD_CHARS)}

INTERVIEW TRANSCRIPT:
{_truncate(transcript, MAX_TRANSCRIPT_CHARS)}"""

    fallback = {
        "answer_quality_score": 0,
        "communication_score": 0,
        "technical_depth_score": 0,
        "overview": "Parsing failed — LLM did not return valid JSON.",
        "strengths": [],
        "areas_for_improvement": [],
    }
    parsed = _call_with_retry(prompt, fallback)
    parsed["answer_quality_score"]   = int(parsed.get("answer_quality_score")   or 0)
    parsed["communication_score"]    = int(parsed.get("communication_score")    or 0)
    parsed["technical_depth_score"]  = int(parsed.get("technical_depth_score")  or 0)
    parsed["overview"]               = parsed.get("overview")               or ""
    parsed["strengths"]              = parsed.get("strengths")              or []
    parsed["areas_for_improvement"]  = parsed.get("areas_for_improvement")  or []
    print("Parsed interview result:", parsed)
    return parsed


# ── Final Summary: combined hiring recommendation ─────────────────────────────

def get_final_summary(pre_eval: dict, interview_overview: dict) -> dict:
    print("👉 Entered llm_client → get_final_summary")

    prompt = f"""You are a senior hiring manager making a final, high-stakes hiring decision.
You have reviewed the candidate's resume evaluation and interview performance scores below.
Synthesize all data points holistically. Consider both strengths and red flags.
Be specific in your summary and provide actionable insights.

OUTPUT RULES (follow exactly):
- Output ONLY a JSON object with double-quoted keys.
- No introductory text, no markdown, no code fences, no trailing explanation.

Expected JSON:
{{
    "final_summary": "<3-4 sentence summary>",
    "key_strengths": ["<strength1>", "<strength2>", "<strength3>"],
    "key_concerns": ["<concern1>", "<concern2>"]
}}

RESUME EVALUATION:
- Technical Skills : {pre_eval.get('technical_score', 'N/A')}
- Communication   : {pre_eval.get('communication_score', 'N/A')}
- Overall Fitment : {pre_eval.get('fitment_score', 'N/A')}
- Summary         : {pre_eval.get('summary', 'N/A')}

INTERVIEW PERFORMANCE:
- Answer Quality  : {interview_overview.get('answer_quality_score', 'N/A')}
- Communication   : {interview_overview.get('communication_score', 'N/A')}
- Technical Depth : {interview_overview.get('technical_depth_score', 'N/A')}
- Overview        : {interview_overview.get('overview', 'N/A')}"""

    fallback = {
        "final_summary": "Parsing failed — LLM did not return valid JSON.",
        "key_strengths": [],
        "key_concerns": [],
    }
    parsed = _call_with_retry(prompt, fallback)
    parsed["final_summary"]          = parsed.get("final_summary")          or ""
    parsed["key_strengths"]          = parsed.get("key_strengths")          or []
    parsed["key_concerns"]           = parsed.get("key_concerns")           or []
    print("Parsed final result:", parsed)
    return parsed

from utils.llm_client import get_interview_analysis

def analyze_interview(jd_text: str, transcript: str) -> dict:
    """
    Takes JD and spoken interview transcript,
    returns LLM analysis dict.
    """
    print("👉 Entered interview_analyzer")
    result = get_interview_analysis(jd_text, transcript)
    print("Interview analysis result:", result)
    return result

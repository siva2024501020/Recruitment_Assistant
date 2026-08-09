from utils.llm_client import get_final_summary

def generate_final_summary(pre_eval: dict, interview_overview: dict) -> dict:
    """
    Takes pre-evaluation and interview analysis results and returns a final summary dict.
    """
    print("👉 Entered final_summarizer")
    result = get_final_summary(pre_eval, interview_overview)
    print("Final summary result:", result)
    return result

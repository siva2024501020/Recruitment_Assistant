from utils.llm_client import get_llm_analysis 

def match_resume(resume_text, jd_text):
    print("👉 Entered matcher")
    result  = get_llm_analysis(resume_text, jd_text)

    print("Result from LLM:", result)
    return result 
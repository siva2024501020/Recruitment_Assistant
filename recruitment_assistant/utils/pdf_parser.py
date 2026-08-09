from PyPDF2 import PdfReader

def extract_text_from_pdf(pdf_file):
    print("👉 Entered pdf_parser")

    reader = PdfReader(pdf_file)
    text = ""
    for page in reader.pages:
        content = page.extract_text()
        if content:
            text += content 
    return text  
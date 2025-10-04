import docx2txt
from pdfminer.high_level import extract_text
import spacy

nlp = spacy.load("en_core_web_sm")

def parse_resume(file_path):
    # Extract text depending on file type
    if file_path.endswith(".pdf"):
        text = extract_text(file_path)
    elif file_path.endswith(".docx"):
        text = docx2txt.process(file_path)
    else:
        return {"skills": [], "education": [], "experience": []}

    doc = nlp(text)

    skills = []
    education = []
    experience = []

    for ent in doc.ents:
        if ent.label_ in ["ORG", "PRODUCT"]:  # rough skills/tech
            skills.append(ent.text)
        elif ent.label_ in ["DATE"]:
            experience.append(ent.text)
        elif ent.label_ in ["GPE", "NORP"]:  # Education institutions / groups
            education.append(ent.text)

    return {
        "skills": list(set(skills)),
        "education": list(set(education)),
        "experience": list(set(experience))
    }

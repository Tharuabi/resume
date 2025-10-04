from flask import Flask, request, jsonify
from flask_cors import CORS
import os, tempfile, pdfplumber, re, json
import requests
from dotenv import load_dotenv

load_dotenv()
GROQ_API_KEY = os.getenv("GROQ_API_KEY")

app = Flask(__name__)
CORS(app)

UPLOAD_FOLDER = "uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

def call_ai(prompt):
    url = "https://api.groq.com/openai/v1/chat/completions"
    headers = {"Authorization": f"Bearer {GROQ_API_KEY}"}
    payload = {
        "model": "llama-3.1-8b-instant",
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.2
    }
    resp = requests.post(url, headers=headers, json=payload)
    return resp.json()["choices"][0]["message"]["content"]

def parse_pdf(file_path):
    with pdfplumber.open(file_path) as pdf:
        return "\n".join([page.extract_text() for page in pdf.pages if page.extract_text()])

@app.route("/analyze", methods=["POST"])
def analyze():
    jd_text = request.form.get("job_description", "")
    file = request.files.get("resume")
    if not file or not jd_text:
        return jsonify({"error": "Missing file or job description"}), 400

    # Save temp file
    with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
        file.save(tmp.name)
        resume_text = parse_pdf(tmp.name)

    # Role Extraction
    role_prompt = f"""
Analyze this resume and identify the most likely role or department:
Resume:
{resume_text[:2000]}
"""
    role = call_ai(role_prompt).strip()

    # Resume Analysis
    analysis_prompt = f"""
You are an ATS Resume Analyzer.

Resume:
{resume_text[:3000]}

Job Description:
{jd_text}

Extract:
1. Skills in resume
2. Education
3. Projects / Work exp
4. Missing skills vs JD
5. Suggested improvements
6. Recommended courses
"""
    analysis = call_ai(analysis_prompt)

    # Scoring
    scoring_prompt = f"""
Job:
{jd_text}

Resume:
{resume_text[:2000]}

Rate fit (1-10). Format:
Score: <num>
Reason: <short reason>
"""
    scoring_output = call_ai(scoring_prompt)
    score_line = next((line for line in scoring_output.splitlines() if line.lower().startswith("score")), "Score: 0")
    reason = scoring_output.split("Reason:")[-1].strip() if "Reason:" in scoring_output else "Not specified"
    try:
        score = float(score_line.split(":")[-1].strip())
    except:
        score = 0.0

    # Decision
    decision_prompt = f"""
Job Description: {jd_text}
Resume: {resume_text[:1500]}
Candidate Score: {score}/10

Clearly explain why this candidate {'was' if score >= 8 else 'was not'} selected.
"""
    decision = call_ai(decision_prompt)

    # Detailed Breakdown
    breakdown_prompt = f"""
ATS Detailed Breakdown:

Job: {jd_text}
Resume: {resume_text[:2500]}
Role: {role}

Output:
- Final Score (out of 10)
- Skills Match %
- Education Relevance
- Experience Match
- Role Fit
- Suggestions
- Recommended courses (with links)
- YouTube resume tips (with links)
"""
    breakdown = call_ai(breakdown_prompt)

    return jsonify({
        "filename": file.filename,
        "role": role,
        "score": score,
        "reason": reason,
        "decision": decision,
        "analysis": analysis,
        "detailed_report": breakdown
    })

if __name__ == "__main__":
    app.run(port=5000, debug=True)

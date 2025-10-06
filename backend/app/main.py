from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import json, os, uuid
from app.models import Submission
from app.s3_utils import upload_json_to_s3
from app.bedrock_utils import call_bedrock_for_scoring, make_scoring_prompt

app = FastAPI(title="Online Exam Portal (AWS S3 enabled)")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

DATASTORE_PATH = os.path.join(os.path.dirname(__file__), "data_store.json")

def load_data():
    if not os.path.exists(DATASTORE_PATH):
        return {"exams": []}
    with open(DATASTORE_PATH, "r", encoding="utf-8") as f:
        return json.load(f)

@app.get("/")
def home():
    return {"message": "Online Exam Portal Backend Running"}

@app.get("/exam/{exam_id}")
def get_exam(exam_id: str):
    data = load_data()
    for exam in data.get("exams", []):
        if exam.get("id") == exam_id:
            # remove correct_option when returning to client
            sanitized = json.loads(json.dumps(exam))
            for q in sanitized.get("questions", []):
                q.pop("correct_option", None)
            return sanitized
    raise HTTPException(status_code=404, detail="Exam not found")

@app.post("/submit")
def submit_exam(submission: Submission):
    data = load_data()
    exam = None
    for e in data.get("exams", []):
        if e.get("id") == submission.exam_id:
            exam = e
            break
    if not exam:
        raise HTTPException(status_code=404, detail="Exam not found")

    total_score = 0.0
    max_score = 0.0
    subjective_results = []

    qmap = {q['id']: q for q in exam.get('questions', [])}

    for ans in submission.answers:
        q = qmap.get(ans.question_id)
        if not q:
            continue
        weight = 1.0
        max_score += weight
        if q.get('type') == 'mcq':
            if q.get('correct_option') is not None and ans.selected_option == q.get('correct_option'):
                total_score += weight
        else:
            prompt = make_scoring_prompt(q.get('text',''), ans.answer_text or '', rubric='')
            resp = call_bedrock_for_scoring(prompt)
            score = float(resp.get('score', 0.0))
            max_s = float(resp.get('max_score', 10.0))
            scaled = weight * (score / max_s) if max_s else 0.0
            total_score += scaled
            subjective_results.append({
                "question_id": ans.question_id,
                "score_raw": score,
                "max_raw": max_s,
                "scaled_score": scaled,
                "feedback": resp.get('feedback', '')
            })

    percentage = (total_score / max_score * 100.0) if max_score else 0.0
    result = {
        "submission_id": str(uuid.uuid4()),
        "exam_id": submission.exam_id,
        "student_name": submission.student_name,
        "student_email": submission.student_email,
        "total_score": total_score,
        "max_score": max_score,
        "percentage": percentage,
        "subjective_details": subjective_results,
    }

    # Save result to S3
    key = f"submissions/{result['submission_id']}.json"
    try:
        s3_url = upload_json_to_s3(result, key)
    except Exception as e:
        s3_url = f"s3-upload-failed: {e}"
    result['s3_url'] = s3_url

    return {"ok": True, "result": result}

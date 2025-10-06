from pydantic import BaseModel
from typing import List, Optional

class Question(BaseModel):
    id: str
    type: str  # "mcq" or "subjective"
    text: str
    options: Optional[List[str]] = None
    correct_option: Optional[int] = None

class Exam(BaseModel):
    id: str
    title: str
    description: Optional[str] = None
    questions: List[Question]

class Answer(BaseModel):
    question_id: str
    answer_text: Optional[str] = None
    selected_option: Optional[int] = None

class Submission(BaseModel):
    exam_id: str
    student_name: str
    student_email: Optional[str] = None
    answers: List[Answer]

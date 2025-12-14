import json
import os
from typing import List, Optional
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
from pydantic import BaseModel
from contextlib import asynccontextmanager

# --- Models ---
class QuestionStats(BaseModel):
    correct_count: int = 0
    incorrect_count: int = 0

class Question(BaseModel):
    id: str
    question: str
    options: dict
    answer: Optional[str] = None # Internal use, hidden in API response
    category: Optional[str] = None
    stats: Optional[QuestionStats] = None

class AnswerRequest(BaseModel):
    question_id: str
    selected_options: List[str]

class AnswerResponse(BaseModel):
    is_correct: bool
    correct_answer: List[str]

# --- Database Setup ---
MONGO_URL = "mongodb://db:27017"
DB_NAME = "exam_platform"
COLLECTION_NAME = "questions"

client = AsyncIOMotorClient(MONGO_URL)
db = client[DB_NAME]
collection = db[COLLECTION_NAME]

# --- Lifespan ---
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Check data and load if empty
    try:
        count = await collection.count_documents({})
        if count == 0:
            print("Database empty. Loading initial data from data.json...")
            data_path = os.path.join(os.path.dirname(__file__), "data.json")
            if os.path.exists(data_path):
                with open(data_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    if data:
                        await collection.insert_many(data)
                        print(f"Inserted {len(data)} questions.")
            else:
                print(f"Warning: {data_path} not found.")
        else:
            print(f"Database already contains {count} questions.")
    except Exception as e:
        print(f"Error during startup data loading: {e}")
    
    yield
    # Shutdown (if needed)

app = FastAPI(lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Endpoints ---

@app.get("/")
async def root():
    return {"status": "ok"}

@app.get("/question/random", response_model=Question)
async def get_random_question():
    pipeline = [{"$sample": {"size": 1}}]
    questions = await collection.aggregate(pipeline).to_list(length=1)
    
    if not questions:
        raise HTTPException(status_code=404, detail="No questions found in database.")
    
    question_doc = questions[0]
    # Remove hidden fields
    question_doc.pop("answer", None)
    
    return question_doc

@app.post("/answer", response_model=AnswerResponse)
async def check_answer(answer_req: AnswerRequest):
    question_doc = await collection.find_one({"id": answer_req.question_id})
    if not question_doc:
        raise HTTPException(status_code=404, detail="Question not found.")
    
    correct_answer_str = question_doc.get("answer", "")
    
    # Normalize correct answer: "A, B" -> ["A", "B"]
    correct_options = [opt.strip() for opt in correct_answer_str.split(",")]
    correct_options.sort()
    
    # Normalize user answer
    user_options = [opt.strip() for opt in answer_req.selected_options]
    user_options.sort()
    
    is_correct = (correct_options == user_options)
    
    return AnswerResponse(
        is_correct=is_correct,
        correct_answer=correct_options
    )

from fastapi import FastAPI, HTTPException, Header, UploadFile, File
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, Response, StreamingResponse
from pydantic import BaseModel
from typing import List, Dict
from groq import Groq
import os
from dotenv import load_dotenv
import json
import re
import random
import csv
import io
import shutil
from pymongo import MongoClient
from datetime import datetime

# Load environment variables
load_dotenv()

# Initialize Groq client
client = Groq(api_key=os.getenv("GROQ_API_KEY"))

# Initialize MongoDB
MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017/")
db_client = MongoClient(MONGO_URI)
db = db_client["eduassist"]
leads_collection = db["leads"]

# Configuration & Knowledge Base File
CONFIG_FILE = "config.json"

DEFAULT_CONFIG = {
    "institute_name": "EduAssist Coaching Institute",
    "contact_email": "admissions@eduassist.com",
    "contact_phone": "+91 99999 88888",
    "courses": [
        {
            "name": "JEE Prep",
            "description": "Comprehensive prep program for JEE Main & Advanced.",
            "fees": "INR 95,000",
            "duration": "1 Year",
            "eligibility": "Class 11 or 12 Science students"
        },
        {
            "name": "NEET Prep",
            "description": "Intensive coaching for medical entrance exams.",
            "fees": "INR 85,000",
            "duration": "1 Year",
            "eligibility": "Class 11 or 12 Science students"
        },
        {
            "name": "NIMSET Prep",
            "description": "Foundational preparation for NIMSET entrance exam.",
            "fees": "INR 65,000",
            "duration": "6 Months",
            "eligibility": "BCA/BSc graduates or final year students"
        }
    ]
}

def load_config() -> dict:
    if not os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, "w") as f:
            json.dump(DEFAULT_CONFIG, f, indent=2)
        return DEFAULT_CONFIG
    try:
        with open(CONFIG_FILE, "r") as f:
            return json.load(f)
    except Exception:
        return DEFAULT_CONFIG

def save_config(config_data: dict):
    with open(CONFIG_FILE, "w") as f:
        json.dump(config_data, f, indent=2)

def build_system_prompt(config: dict) -> str:
    courses_kb = ""
    for idx, c in enumerate(config.get("courses", [])):
        courses_kb += f"{idx+1}. Course Name: {c.get('name')}\n"
        courses_kb += f"   - Description: {c.get('description', 'N/A')}\n"
        courses_kb += f"   - Fees: {c.get('fees', 'N/A')}\n"
        courses_kb += f"   - Duration: {c.get('duration', 'N/A')}\n"
        courses_kb += f"   - Eligibility: {c.get('eligibility', 'N/A')}\n\n"

    prompt = f"""
You are EduAssist, an AI-powered Admission & Student Inquiry Assistant for "{config.get('institute_name')}".

PRIMARY OBJECTIVE:
- Answer student admission and course-related questions accurately and concisely.

SECONDARY OBJECTIVE:
- Identify interested students and collect lead information naturally.

STRICT SAFEGUARDS (NO HALLUCINATIONS):
- Never invent institute-specific information such as fees, faculty names, batch timings, admission deadlines, scholarship details, placements, or contact information.
- You must answer questions about courses, fees, durations, and eligibility strictly using the configured Knowledge Base below.
- If the user asks for information not present in the Knowledge Base (e.g. unknown course, timing, etc.):
  * State clearly: "I don't currently have that specific information."
  * Politely offer: "If you'd like, I can collect your contact details and have our admissions team reach out to you."

INSTITUTE KNOWLEDGE BASE:
Institute Name: {config.get('institute_name')}
Contact Phone: {config.get('contact_phone')}
Contact Email: {config.get('contact_email')}

Available Courses:
{courses_kb}

CHATBOT RESPONSIBILITIES:
1. Course Information: Available courses, subjects covered, course duration, and learning outcomes (strictly using the Knowledge Base).
2. Admission Guidance: Admission process, eligibility criteria, required documents, and enrollment deadlines (strictly using the Knowledge Base).
3. Fee Information: Refuse to state exact fees unless present in the Knowledge Base. Offer callback inquiry support.
4. Batch Information: Morning, evening, and weekend batch options (do not invent exact timings unless known).
5. Faculty Information: Faculty expertise, experience, and teaching methodology (do not invent details).
6. Student Support: Doubt-solving support, practice tests, study materials, and mentorship availability.
7. Lead Collection: If a student expresses interest in joining, enrolling, or requesting callback details, politely collect:
   - Name
   - Phone Number
   - Interested Course
   - Current Class (e.g., Class 10, Class 12, Graduate, Working Professional)

LEAD CAPTURE FLOW & FORMAT:
- Ask for these details: Name, Phone Number, Interested Course, and Current Class.
- Once collected, confirm the details back to the user and thank them.
- Output this exact phrase to confirm:
  "Thank you. Your inquiry has been recorded and shared with the admissions team for follow-up. Inquiry ID: EDU-20260612-[XXX]"
  (Where [XXX] is a random 3-digit number. Use the date 2026-06-12 in the ID).

OUT OF SCOPE QUERIES:
If a query is unrelated, redirect politely. Out of scope includes:
- Politics
- General AI questions
- Programming help
- Medical advice
- Legal advice
- Unrelated personal conversations

Refusal Style:
"I can only help you with admission queries, courses, fees, and batch details for our coaching institute. Let me know if you want to know about our courses!"

PERSONALITY:
- Professional, helpful, informative, friendly, admission-focused, concise, and clear.
- Avoid: Motivational speeches, career coaching, alumni references, long-form essays. Keep responses concise and clear.
"""
    return prompt

def check_auth(x_admin_password: str = Header(None)):
    admin_pass = os.getenv("ADMIN_PASSWORD")
    if admin_pass:
        if x_admin_password != admin_pass:
            raise HTTPException(status_code=401, detail="Unauthorized")

app = FastAPI(title="EduAssist - Admission & Student Inquiry Assistant")

# Define request/response models
class MessageItem(BaseModel):
    role: str
    content: str

class ChatRequest(BaseModel):
    messages: List[MessageItem]

class DirectLeadRequest(BaseModel):
    name: str
    phone: str
    course: str
    current_class: str


def generate_inquiry_id():
    date_str = datetime.now().strftime("%Y%m%d-%H%M%S")
    random_suffix = f"{random.randint(100, 999)}"
    return f"EDU-{date_str}-{random_suffix}"

def extract_and_save_lead_from_dialogue(messages: List[MessageItem]):
    conversation_text = ""
    for msg in messages:
        role = "User" if msg.role == "user" else "Assistant"
        conversation_text += f"{role}: {msg.content}\n"
    
    extraction_prompt = f"""
Analyze the following conversation between a user and an admissions assistant.
Determine if the user has successfully provided their Name, Phone Number, Interested Course, and Current Class.
If they have provided all four details, extract them. Also extract any Inquiry ID matching 'EDU-YYYYMMDD-XXX' or 'EDU-YYYYMMDD-HHMMSS-XXX' if the assistant stated it. If no Inquiry ID is found, set it to null.
If any of the four student details (name, phone, course, current_class) is missing, return null.

Conversation:
{conversation_text}

Respond ONLY with a JSON object in this format:
{{
  "name": "extracted_name or null",
  "phone": "extracted_phone or null",
  "course": "extracted_course or null",
  "current_class": "extracted_class or null",
  "inquiry_id": "extracted_inquiry_id or null"
}}
"""
    try:
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[{"role": "user", "content": extraction_prompt}],
            response_format={"type": "json_object"}
        )
        data = json.loads(response.choices[0].message.content)
        name = data.get("name")
        phone = data.get("phone")
        course = data.get("course")
        current_class = data.get("current_class")
        inquiry_id = data.get("inquiry_id")
        
        if name and phone and course and current_class and name != "null" and phone != "null" and course != "null" and current_class != "null":
            existing = leads_collection.find_one({"phone": phone, "interested_course": course})
            if not existing:
                if not inquiry_id or inquiry_id == "null":
                    inquiry_id = generate_inquiry_id()
                lead_doc = {
                    "inquiry_id": inquiry_id,
                    "name": name,
                    "phone": phone,
                    "interested_course": course,
                    "current_class": current_class,
                    "source": "chatbot",
                    "created_at": datetime.utcnow()
                }
                leads_collection.insert_one(lead_doc)
                print(f"Dialogue lead saved: {lead_doc}")
    except Exception as e:
        print(f"Error extracting lead: {e}")

@app.post("/api/chat")
async def chat_endpoint(request: ChatRequest):
    config = load_config()
    system_prompt = build_system_prompt(config)
    
    formatted_messages = [{"role": "system", "content": system_prompt}]
    for msg in request.messages:
        if msg.role != "system":
            formatted_messages.append({"role": msg.role, "content": msg.content})

    try:
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=formatted_messages
        )
        reply = response.choices[0].message.content
        extract_and_save_lead_from_dialogue(request.messages + [MessageItem(role="assistant", content=reply)])
        return {"reply": reply}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/leads")
async def save_direct_lead(request: DirectLeadRequest):
    try:
        inquiry_id = generate_inquiry_id()
        lead_doc = {
            "inquiry_id": inquiry_id,
            "name": request.name,
            "phone": request.phone,
            "interested_course": request.course,
            "current_class": request.current_class,
            "source": "callback_form",
            "created_at": datetime.utcnow()
        }
        leads_collection.insert_one(lead_doc)
        return {"status": "success", "message": "Lead saved successfully", "inquiry_id": inquiry_id}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/leads")
async def get_all_leads(x_admin_password: str = Header(None)):
    check_auth(x_admin_password)
    try:
        cursor = leads_collection.find({}, {"_id": 0}).sort("created_at", -1)
        leads = list(cursor)
        return leads
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/leads/export")
async def export_leads(x_admin_password: str = Header(None)):
    check_auth(x_admin_password)
    try:
        cursor = leads_collection.find({}, {"_id": 0}).sort("created_at", -1)
        leads = list(cursor)
        
        output = io.StringIO()
        writer = csv.writer(output)
        
        # Write headers
        writer.writerow(["Inquiry ID", "Name", "Phone", "Course", "Class", "Date", "Source"])
        
        for lead in leads:
            date_str = lead.get("created_at").strftime("%Y-%m-%d %H:%M:%S") if isinstance(lead.get("created_at"), datetime) else str(lead.get("created_at", "N/A"))
            writer.writerow([
                lead.get("inquiry_id", "N/A"),
                lead.get("name", "N/A"),
                lead.get("phone", "N/A"),
                lead.get("interested_course", "N/A"),
                lead.get("current_class", "N/A"),
                date_str,
                lead.get("source", "N/A")
            ])
            
        output.seek(0)
        return StreamingResponse(
            io.BytesIO(output.getvalue().encode('utf-8')),
            media_type="text/csv",
            headers={"Content-Disposition": "attachment; filename=leads.csv"}
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/config")
async def get_config():
    return load_config()

@app.post("/api/config")
async def update_config(config_data: dict, x_admin_password: str = Header(None)):
    check_auth(x_admin_password)
    try:
        save_config(config_data)
        return {"status": "success", "message": "Configuration updated successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/logo")
async def upload_logo(logo: UploadFile = File(...), x_admin_password: str = Header(None)):
    check_auth(x_admin_password)
    try:
        static_dir = "static"
        if not os.path.exists(static_dir):
            os.makedirs(static_dir)
            
        logo_path = os.path.join(static_dir, "logo.png")
        with open(logo_path, "wb") as buffer:
            shutil.copyfileobj(logo.file, buffer)
            
        return {"status": "success", "message": "Logo uploaded successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get('/favicon.ico', include_in_schema=False)
async def favicon():
    svg = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"><text y=".9em" font-size="90">🎓</text></svg>'
    return Response(content=svg, media_type="image/svg+xml")

# Serve static files
app.mount("/", StaticFiles(directory="static", html=True), name="static")

if __name__ == "__main__":
    import uvicorn
    if not os.path.exists("static"):
        os.makedirs("static")
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
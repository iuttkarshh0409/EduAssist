# 🧠 EduAssist — Admission & Student Inquiry Assistant

> **EduAssist** is an AI-powered chatbot designed for coaching institutes to answer prospective student queries instantly and help capture qualified leads.

EduAssist guides prospective students and parents through course details, admission processes, fee structures, batch schedules, faculty information, and support services. It naturally collects leads when appropriate and stores them for future follow-up.

---

## 🚀 Key Features

*   🎯 **Purpose-Built Workspace** - Scoped strictly for coaching institute admissions and inquiries.
*   📋 **Course Information** - Guides users on available courses, subjects, durations, and outcomes.
*   💳 **Fee & Scholarship Assistance** - Explains fee structure, installments, and scholarships.
*   📅 **Batch & Schedule Details** - Shares morning, evening, and weekend timings.
*   👥 **Faculty & Support Insights** - Explains faculty expertise and doubt-solving resources.
*   📥 **Lead Capture Flow** - Politely collects Name, Phone Number, and Interested Course when interest is shown, persisting them in `leads.json`.
*   🛡️ **Out of Scope Redirection** - Politely filters out unrelated topics (politics, general AI, programming, etc.).
*   ⚡ **Preset Suggestion Chips** - Instantly fires common queries with one click.
*   🕒 **Context Timestamps** - Uses *Luxon* for natural dynamic message times.
*   🔔 **Interaction Feedback** - Tooltips using *Floating UI*.
*   ⚠️ **Confirmations Setup** - Clean warning dialogs using *SweetAlert2*.

---

## 🛠️ Tech Stack

| Layer | Tools |
| :--- | :--- |
| **Frontend** | Vanilla HTML5, CSS3, JavaScript (ES6+) |
| **Backend / AI** | FastAPI (Python) & Groq API |
| **Animations** | AOS (Animate on Scroll) |
| **Timestamps** | Luxon.js |
| **Tooltips** | Floating UI / Tippy.js |
| **Modals** | SweetAlert2 |

---

## 🧪 Run Locally

1. **Configure Environment**
   Create a `.env` file in the root of the project:
   ```env
   GROQ_API_KEY=your_actual_api_key_here
   ```

2. **Install and Run**
   ```bash
   pip install -r requirements.txt
   python main.py
   ```
   *Serves locally at `http://127.0.0.1:8000/`*

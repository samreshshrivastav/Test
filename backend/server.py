from fastapi import FastAPI, APIRouter, HTTPException, Header, Response, Request
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field
from typing import List, Optional, Dict
import uuid
from datetime import datetime, timezone, timedelta
from emergentintegrations.llm.chat import LlmChat, UserMessage
import json
import time

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# LLM setup
EMERGENT_LLM_KEY = os.environ.get('EMERGENT_LLM_KEY')

# Create the main app without a prefix
app = FastAPI()

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# Pydantic Models
class User(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    email: str
    name: str
    picture: Optional[str] = None
    role: str = "student"  # student or employer
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    quiz_completed: bool = False
    
class Session(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    session_token: str
    expires_at: datetime
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class QuizQuestion(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    question: str
    options: List[str]
    category: str  # interests, skills, personality, likes, dislikes
    question_type: str = "single_choice"  # single_choice, multi_choice, branching
    industry_context: Optional[str] = None  # technology, business, creative, healthcare, etc.
    follow_up_mapping: Optional[Dict[str, str]] = None  # Maps answers to next question categories
    importance_weight: float = 1.0  # How much this question influences career suggestions

class DynamicQuizSession(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    current_question_index: int = 0
    responses: Dict[str, str] = {}
    identified_interests: List[str] = []
    suggested_paths: List[str] = []
    session_complete: bool = False
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class QuizResponse(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    responses: Dict[str, str]  # question_id -> selected_option
    completed_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class CareerSuggestion(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    career_title: str
    description: str
    match_percentage: float
    required_skills: List[str]
    growth_potential: str
    average_salary: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class CareerRoadmap(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    detailed_analysis: str
    strengths: List[str]
    areas_for_improvement: List[str]
    career_milestones: List[Dict[str, str]]
    recommended_timeline: str
    industry_insights: str
    networking_suggestions: List[str]
    expert_consultation_available: bool = True
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class SkillGapAnalysis(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    career_title: str
    missing_skills: List[str]
    existing_skills: List[str]
    recommended_courses: List[Dict[str, str]]
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

# Authentication helper
async def get_current_user(request: Request) -> Optional[User]:
    # Try to get session_token from cookies first, then from headers
    session_token = request.cookies.get('session_token')
    if not session_token:
        auth_header = request.headers.get('Authorization')
        if auth_header and auth_header.startswith('Bearer '):
            session_token = auth_header.split(' ')[1]
    
    if not session_token:
        return None
    
    # Check if session exists and is valid
    session = await db.sessions.find_one({
        "session_token": session_token,
        "expires_at": {"$gt": datetime.now(timezone.utc)}
    })
    
    if not session:
        return None
    
    # Get user
    user = await db.users.find_one({"id": session["user_id"]})
    if user:
        return User(**user)
    return None

# Auth endpoints
@api_router.get("/auth/session-data")
async def get_session_data(x_session_id: str = Header(...)):
    try:
        # Call Emergent auth service
        import aiohttp
        async with aiohttp.ClientSession() as session:
            async with session.get(
                "https://demobackend.emergentagent.com/auth/v1/env/oauth/session-data",
                headers={"X-Session-ID": x_session_id}
            ) as response:
                if response.status != 200:
                    raise HTTPException(status_code=400, detail="Invalid session ID")
                
                data = await response.json()
                
                # Create or get user
                user_data = {
                    "email": data["email"],
                    "name": data["name"],
                    "picture": data.get("picture"),
                    "role": "student"  # default role
                }
                
                # Check if user exists
                existing_user = await db.users.find_one({"email": data["email"]})
                if existing_user:
                    user = User(**existing_user)
                else:
                    user = User(**user_data)
                    await db.users.insert_one(user.dict())
                
                # Create session
                session_data = Session(
                    user_id=user.id,
                    session_token=data["session_token"],
                    expires_at=datetime.now(timezone.utc) + timedelta(days=7)
                )
                await db.sessions.insert_one(session_data.dict())
                
                return {
                    "user": user.dict(),
                    "session_token": data["session_token"]
                }
    
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@api_router.post("/auth/logout")
async def logout(request: Request, response: Response):
    user = await get_current_user(request)
    if user:
        # Remove session from database
        session_token = request.cookies.get('session_token')
        if session_token:
            await db.sessions.delete_one({"session_token": session_token})
    
    # Clear cookie
    response.delete_cookie("session_token", path="/", secure=True, samesite="none")
    return {"message": "Logged out successfully"}

@api_router.get("/auth/me")
async def get_current_user_info(request: Request):
    user = await get_current_user(request)
    if not user:
        raise HTTPException(status_code=401, detail="Not authenticated")
    return user

# Quiz endpoints
@api_router.get("/quiz/questions")
async def get_quiz_questions():
    """Get all questions (for admin/testing purposes)"""
    questions = await db.quiz_questions.find().to_list(length=None)
    if not questions:
        await seed_quiz_questions()
        questions = await db.quiz_questions.find().to_list(length=None)
    return [QuizQuestion(**q) for q in questions]

@api_router.get("/quiz/next-question")
async def get_next_question(request: Request):
    """Get the next question for the user based on their previous responses"""
    user = await get_current_user(request)
    if not user:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    # Get user's current responses
    quiz_session = await db.dynamic_quiz_sessions.find_one({"user_id": user.id})
    responses = quiz_session.get("responses", {}) if quiz_session else {}
    
    # Get next question
    next_question = await get_next_question_for_user(user.id, responses)
    
    if next_question:
        return {
            "question": next_question,
            "progress": len(responses),
            "has_more": True
        }
    else:
        return {
            "question": None,
            "progress": len(responses),
            "has_more": False,
            "message": "Quiz completed! Ready to generate career suggestions."
        }

@api_router.post("/quiz/answer")
async def submit_quiz_answer(answer_data: dict, request: Request):
    """Submit a single answer and get the next question"""
    user = await get_current_user(request)
    if not user:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    question_id = answer_data.get("question_id")
    answer = answer_data.get("answer")
    
    if not question_id or not answer:
        raise HTTPException(status_code=400, detail="Question ID and answer are required")
    
    # Update user's responses
    session = await db.dynamic_quiz_sessions.find_one({"user_id": user.id})
    if session:
        session["responses"][question_id] = answer
        await db.dynamic_quiz_sessions.update_one(
            {"user_id": user.id},
            {"$set": {"responses": session["responses"]}}
        )
    else:
        new_session = DynamicQuizSession(
            user_id=user.id,
            responses={question_id: answer}
        )
        await db.dynamic_quiz_sessions.insert_one(new_session.dict())
    
    # Get next question
    next_question = await get_next_question_for_user(user.id, {question_id: answer})
    
    if next_question:
        return {
            "question": next_question,
            "progress": len(session["responses"]) if session else 1,
            "has_more": True
        }
    else:
        return {
            "question": None,
            "progress": len(session["responses"]) if session else 1,
            "has_more": False,
            "message": "Quiz completed! Ready to generate career suggestions."
        }

@api_router.post("/quiz/submit")
async def submit_quiz(request: Request):
    """Complete the dynamic quiz and generate career suggestions"""
    user = await get_current_user(request)
    if not user:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    # Get user's dynamic quiz session
    session = await db.dynamic_quiz_sessions.find_one({"user_id": user.id})
    if not session or not session.get("responses"):
        raise HTTPException(status_code=400, detail="No quiz responses found")
    
    responses = session["responses"]
    
    # Clear any existing career suggestions for this user to avoid duplicates
    await db.career_suggestions.delete_many({"user_id": user.id})
    
    # Save quiz response (update existing or create new)
    existing_response = await db.quiz_responses.find_one({"user_id": user.id})
    if existing_response:
        await db.quiz_responses.update_one(
            {"user_id": user.id},
            {"$set": {"responses": responses, "completed_at": datetime.now(timezone.utc)}}
        )
    else:
        quiz_response = QuizResponse(
            user_id=user.id,
            responses=responses
        )
        await db.quiz_responses.insert_one(quiz_response.dict())
    
    # Mark user as quiz completed and session as complete
    await db.users.update_one(
        {"id": user.id},
        {"$set": {"quiz_completed": True}}
    )
    await db.dynamic_quiz_sessions.update_one(
        {"user_id": user.id},
        {"$set": {"session_complete": True}}
    )
    
    # Generate AI career suggestions with enhanced context from dynamic responses
    career_suggestions = await generate_enhanced_career_suggestions(user.id, responses)
    
    return {
        "message": "Dynamic quiz completed successfully",
        "total_questions_answered": len(responses),
        "career_suggestions": career_suggestions
    }

@api_router.post("/quiz/reset")
async def reset_quiz(request: Request):
    """Reset the quiz to start over"""
    user = await get_current_user(request)
    if not user:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    # Delete existing session and responses
    await db.dynamic_quiz_sessions.delete_one({"user_id": user.id})
    await db.quiz_responses.delete_one({"user_id": user.id})
    await db.career_suggestions.delete_many({"user_id": user.id})
    
    # Mark user as not completed
    await db.users.update_one(
        {"id": user.id},
        {"$set": {"quiz_completed": False}}
    )
    
    return {"message": "Quiz reset successfully"}

# Career suggestions endpoints
@api_router.get("/career/suggestions")
async def get_career_suggestions(request: Request):
    user = await get_current_user(request)
    if not user:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    suggestions = await db.career_suggestions.find({"user_id": user.id}).to_list(length=None)
    return [CareerSuggestion(**s) for s in suggestions]

@api_router.get("/career/skill-gap/{career_title}")
async def get_skill_gap_analysis(career_title: str, request: Request):
    user = await get_current_user(request)
    if not user:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    # Get user's quiz responses
    quiz_response = await db.quiz_responses.find_one({"user_id": user.id})
    if not quiz_response:
        raise HTTPException(status_code=404, detail="Quiz not completed")
    
    # Generate skill gap analysis
    analysis = await generate_skill_gap_analysis(user.id, career_title, quiz_response["responses"])
    
    return analysis

# Employer endpoints
@api_router.get("/employer/candidates")
async def get_candidates(request: Request, skill: Optional[str] = None):
    user = await get_current_user(request)
    if not user or user.role != "employer":
        raise HTTPException(status_code=403, detail="Access denied")
    
    # Get all users who completed quiz
    filter_query = {"quiz_completed": True, "role": "student"}
    users = await db.users.find(filter_query).to_list(length=None)
    
    candidates = []
    for u in users:
        # Get their career suggestions
        suggestions = await db.career_suggestions.find({"user_id": u["id"]}).to_list(3)
        candidates.append({
            "user": User(**u),
            "career_interests": [s["career_title"] for s in suggestions],
            "skills": await extract_user_skills(u["id"])
        })
    
    return candidates

# Helper functions
def create_dynamic_question_tree():
    """Create a dynamic question tree that branches based on user responses"""
    
    # Starter questions to identify broad interests
    starter_questions = [
        {
            "id": "starter_work_environment",
            "question": "What type of work environment energizes you the most?",
            "options": [
                "🖥️ Tech-focused with computers and digital tools",
                "🏢 Business-oriented with meetings and strategy",
                "🎨 Creative space with design and innovation",
                "👥 People-centered helping others",
                "🔬 Research and analysis focused",
                "🏗️ Hands-on building and creating"
            ],
            "category": "interests",
            "question_type": "branching",
            "follow_up_mapping": {
                "🖥️ Tech-focused with computers and digital tools": "technology_deep_dive",
                "🏢 Business-oriented with meetings and strategy": "business_deep_dive",
                "🎨 Creative space with design and innovation": "creative_deep_dive",
                "👥 People-centered helping others": "people_deep_dive",
                "🔬 Research and analysis focused": "research_deep_dive",
                "🏗️ Hands-on building and creating": "hands_on_deep_dive"
            }
        }
    ]
    
    # Technology deep dive questions
    tech_questions = [
        {
            "id": "tech_software_area",
            "question": "In software development, which area excites you most?",
            "options": [
                "🎨 UI/UX Design - Creating beautiful user interfaces",
                "📋 Business Analysis - Understanding requirements and workflows", 
                "💻 Coding & Development - Writing algorithms and applications",
                "🧪 Testing & Quality Assurance - Ensuring software works perfectly",
                "📊 Data Analysis - Finding insights from data",
                "⚙️ DevOps & Infrastructure - Managing servers and deployments",
                "🔒 Cybersecurity - Protecting systems and data"
            ],
            "category": "interests",
            "industry_context": "technology",
            "importance_weight": 2.0
        },
        {
            "id": "tech_work_style",
            "question": "What's your preferred way to work on tech projects?",
            "options": [
                "🎯 Solo deep work - Focus on complex problems alone",
                "👥 Collaborative team - Brainstorm and build together",
                "🚀 Fast prototyping - Quickly test ideas and iterate",
                "📚 Research-first - Thoroughly plan before building",
                "🔄 Agile sprints - Short bursts with regular feedback"
            ],
            "category": "work_style",
            "industry_context": "technology"
        },
        {
            "id": "tech_problem_type",
            "question": "What type of tech problems get you excited?",
            "options": [
                "🧩 Complex algorithms and optimization",
                "🎮 Interactive user experiences",
                "🏗️ Large-scale system architecture", 
                "🔍 Data patterns and machine learning",
                "🛡️ Security vulnerabilities and solutions",
                "📱 Mobile and cross-platform development"
            ],
            "category": "problem_solving",
            "industry_context": "technology"
        }
    ]
    
    # Business deep dive questions
    business_questions = [
        {
            "id": "business_function_area",
            "question": "Which business function resonates with you most?",
            "options": [
                "📈 Strategy & Growth - Planning company direction",
                "💰 Finance & Investment - Managing money and resources",
                "📢 Marketing & Brand - Connecting with customers",
                "👥 People & Culture - Building great teams",
                "⚙️ Operations & Process - Making things run smoothly",
                "🤝 Sales & Relationships - Building client connections",
                "📊 Analytics & Insights - Data-driven decision making"
            ],
            "category": "interests",
            "industry_context": "business",
            "importance_weight": 2.0
        },
        {
            "id": "business_scale_preference",
            "question": "What business environment appeals to you?",
            "options": [
                "🚀 Startup - Fast-paced, wear many hats",
                "🏢 Corporate - Structured, specialized roles",
                "🏛️ Non-profit - Mission-driven, social impact",
                "🏪 Small business - Close-knit, direct impact",
                "🌐 Consulting - Variety of clients and challenges"
            ],
            "category": "work_environment",
            "industry_context": "business"
        }
    ]
    
    # Creative deep dive questions
    creative_questions = [
        {
            "id": "creative_medium_preference",
            "question": "Which creative medium speaks to you most?",
            "options": [
                "🎨 Visual Design - Graphics, illustrations, layouts",
                "✍️ Written Content - Stories, articles, copy",
                "🎥 Video & Motion - Films, animations, editing",
                "🎵 Audio & Music - Podcasts, music, sound design",
                "🏗️ 3D & Spatial - Architecture, product design",
                "🎭 Performance & Experience - Events, theater, interactive"
            ],
            "category": "interests",
            "industry_context": "creative",
            "importance_weight": 2.0
        },
        {
            "id": "creative_purpose",
            "question": "What drives your creative work?",
            "options": [
                "💡 Innovation - Creating something completely new",
                "❤️ Emotional impact - Moving and inspiring people",
                "📚 Storytelling - Sharing narratives and experiences",
                "🎯 Problem solving - Creative solutions to challenges",
                "🌍 Social change - Art that makes a difference"
            ],
            "category": "motivation",
            "industry_context": "creative"
        }
    ]
    
    # People-focused deep dive questions
    people_questions = [
        {
            "id": "people_helping_style",
            "question": "How do you prefer to help people?",
            "options": [
                "🩺 Healthcare - Direct medical/wellness support",
                "📚 Education - Teaching and developing minds",
                "⚖️ Advocacy - Fighting for rights and justice",
                "💭 Counseling - Mental health and guidance",
                "🏘️ Community - Building stronger neighborhoods",
                "🤝 Coaching - Helping others reach their potential"
            ],
            "category": "interests",
            "industry_context": "people_focused",
            "importance_weight": 2.0
        }
    ]
    
    # Universal personality and skills questions
    universal_questions = [
        {
            "id": "leadership_style",
            "question": "What's your natural leadership approach?",
            "options": [
                "🎯 Visionary - Paint the big picture and inspire",
                "🤝 Collaborative - Build consensus and teamwork",
                "📊 Analytical - Lead with data and logic",
                "⚡ Decisive - Make quick decisions and take action",
                "🌱 Mentoring - Develop others and support growth",
                "🔄 Adaptive - Flexible based on situation"
            ],
            "category": "leadership",
            "importance_weight": 1.5
        },
        {
            "id": "communication_preference",
            "question": "How do you communicate best?",
            "options": [
                "🗣️ Verbal presentations - Speaking to groups",
                "✍️ Written communication - Detailed documents",
                "🎨 Visual storytelling - Charts, diagrams, design",
                "👥 One-on-one conversations - Personal connections",
                "💬 Digital collaboration - Slack, video calls",
                "🎭 Creative expression - Through art or performance"
            ],
            "category": "communication"
        },
        {
            "id": "work_energy_pattern",
            "question": "When do you do your best work?",
            "options": [
                "🌅 Early morning - Fresh start to the day",
                "☀️ Mid-day - Peak energy hours",
                "🌙 Evening/night - Quiet focus time",
                "⚡ Deadline pressure - Thrive under urgency",
                "🔄 Flexible rhythm - Varies by project",
                "🌊 Natural flow - When inspiration strikes"
            ],
            "category": "work_patterns"
        },
        {
            "id": "learning_style",
            "question": "How do you learn new skills best?",
            "options": [
                "🛠️ Hands-on practice - Learning by doing",
                "📚 Structured courses - Step-by-step curriculum",
                "👥 Peer learning - Collaborating with others",
                "🎥 Visual tutorials - Videos and demonstrations",
                "🧪 Experimentation - Trial and error approach",
                "📖 Reading & research - Deep study and analysis"
            ],
            "category": "learning_style"
        }
    ]
    
    return {
        "starter": starter_questions,
        "technology_deep_dive": tech_questions,
        "business_deep_dive": business_questions,
        "creative_deep_dive": creative_questions,
        "people_deep_dive": people_questions,
        "universal": universal_questions
    }

async def seed_quiz_questions():
    # Clear existing questions
    await db.quiz_questions.delete_many({})
    
    # Create dynamic question tree
    question_tree = create_dynamic_question_tree()
    
    # Flatten all questions for storage
    all_questions = []
    for category, questions in question_tree.items():
        for q in questions:
            q["tree_category"] = category
            all_questions.append(QuizQuestion(**q))
    
    # Insert into database
    await db.quiz_questions.insert_many([q.dict() for q in all_questions])
    print(f"✅ Seeded {len(all_questions)} dynamic questions")

async def get_next_question_for_user(user_id: str, responses: Dict[str, str]) -> Optional[QuizQuestion]:
    """Get the next question based on user's previous responses"""
    
    # Get or create quiz session
    session = await db.dynamic_quiz_sessions.find_one({"user_id": user_id})
    if not session:
        session = DynamicQuizSession(user_id=user_id)
        await db.dynamic_quiz_sessions.insert_one(session.dict())
    else:
        session = DynamicQuizSession(**session)
    
    # Update session with new responses
    session.responses.update(responses)
    
    # Get all questions
    all_questions = await db.quiz_questions.find().to_list(length=None)
    
    # If no responses yet, start with starter questions
    if not session.responses:
        starter_questions = [q for q in all_questions if q.get("tree_category") == "starter"]
        if starter_questions:
            return QuizQuestion(**starter_questions[0])
    
    # Find what questions user has already answered
    answered_question_ids = set(session.responses.keys())
    
    # Determine next question category based on responses
    next_category = determine_next_category(session.responses, all_questions)
    
    # Get questions from the determined category that haven't been answered
    category_questions = [
        q for q in all_questions 
        if q.get("tree_category") == next_category and q["id"] not in answered_question_ids
    ]
    
    if category_questions:
        # Update session
        session.current_question_index += 1
        await db.dynamic_quiz_sessions.update_one(
            {"user_id": user_id},
            {"$set": session.dict()}
        )
        return QuizQuestion(**category_questions[0])
    
    # If no more questions in current category, try universal questions
    universal_questions = [
        q for q in all_questions 
        if q.get("tree_category") == "universal" and q["id"] not in answered_question_ids
    ]
    
    if universal_questions and len(session.responses) < 15:  # Limit total questions
        return QuizQuestion(**universal_questions[0])
    
    # Mark session as complete
    session.session_complete = True
    await db.dynamic_quiz_sessions.update_one(
        {"user_id": user_id},
        {"$set": {"session_complete": True}}
    )
    
    return None

def determine_next_category(responses: Dict[str, str], all_questions: List[Dict]) -> str:
    """Determine the next question category based on user responses"""
    
    # Find the starter question and its follow-up mapping
    for question in all_questions:
        if question.get("id") == "starter_work_environment":
            follow_up_mapping = question.get("follow_up_mapping", {})
            
            # Find user's response to starter question
            user_response = responses.get("starter_work_environment")
            if user_response and user_response in follow_up_mapping:
                return follow_up_mapping[user_response]
    
    # Default to universal questions if no specific path found
    return "universal"

# Original static questions as fallback
static_questions = [
        # Interests (5 questions)
        {
            "question": "Which type of work environment appeals to you most?",
            "options": ["Creative studio", "Corporate office", "Outdoor field", "Research lab", "Tech startup"],
            "category": "interests"
        },
        {
            "question": "What kind of problems do you enjoy solving?",
            "options": ["Technical challenges", "People-related issues", "Creative puzzles", "Business strategy", "Scientific mysteries"],
            "category": "interests"
        },
        {
            "question": "Which industry excites you the most?",
            "options": ["Technology", "Healthcare", "Education", "Finance", "Entertainment"],
            "category": "interests"
        },
        {
            "question": "What motivates you at work?",
            "options": ["Making a difference", "Financial success", "Recognition", "Learning new things", "Working with others"],
            "category": "interests"
        },
        {
            "question": "Which work style suits you best?",
            "options": ["Independent work", "Team collaboration", "Leadership roles", "Supporting others", "Flexible mix"],
            "category": "interests"
        },
        
        # Skills (5 questions)
        {
            "question": "How would you rate your communication skills?",
            "options": ["Excellent", "Good", "Average", "Needs improvement", "Poor"],
            "category": "skills"
        },
        {
            "question": "How comfortable are you with technology?",
            "options": ["Expert level", "Advanced", "Intermediate", "Basic", "Beginner"],
            "category": "skills"
        },
        {
            "question": "How are your analytical thinking skills?",
            "options": ["Very strong", "Strong", "Moderate", "Developing", "Weak"],
            "category": "skills"
        },
        {
            "question": "How do you handle leadership responsibilities?",
            "options": ["Natural leader", "Comfortable leading", "Situational leader", "Prefer following", "Avoid leadership"],
            "category": "skills"
        },
        {
            "question": "How creative would you consider yourself?",
            "options": ["Highly creative", "Creative", "Moderately creative", "Somewhat creative", "Not creative"],
            "category": "skills"
        },
        
        # Personality (5 questions)
        {
            "question": "In social situations, you tend to be:",
            "options": ["Very outgoing", "Outgoing", "Balanced", "Reserved", "Very reserved"],
            "category": "personality"
        },
        {
            "question": "When facing deadlines, you:",
            "options": ["Thrive under pressure", "Work well with pressure", "Manage adequately", "Feel stressed", "Struggle significantly"],
            "category": "personality"
        },
        {
            "question": "Your approach to new challenges is:",
            "options": ["Embrace eagerly", "Accept willingly", "Approach cautiously", "Feel anxious", "Avoid if possible"],
            "category": "personality"
        },
        {
            "question": "You prefer work that requires:",
            "options": ["Constant variety", "Some variety", "Balanced routine", "Mostly routine", "Complete routine"],
            "category": "personality"
        },
        {
            "question": "Your decision-making style is:",
            "options": ["Quick and intuitive", "Thoughtful and fast", "Balanced approach", "Careful and slow", "Very deliberate"],
            "category": "personality"
        },
        
        # Likes (5 questions)
        {
            "question": "What type of tasks do you enjoy most?",
            "options": ["Analyzing data", "Creating content", "Helping people", "Building things", "Strategizing"],
            "category": "likes"
        },
        {
            "question": "Which work setting do you prefer?",
            "options": ["Quiet and focused", "Collaborative and social", "Dynamic and changing", "Structured and organized", "Flexible and varied"],
            "category": "likes"
        },
        {
            "question": "What gives you the most satisfaction?",
            "options": ["Completing projects", "Learning new skills", "Helping others succeed", "Solving problems", "Creating something new"],
            "category": "likes"
        },
        {
            "question": "Which type of recognition matters most to you?",
            "options": ["Public recognition", "Financial rewards", "Personal satisfaction", "Peer respect", "Career advancement"],
            "category": "likes"
        },
        {
            "question": "What pace of work do you prefer?",
            "options": ["Fast-paced and urgent", "Steady with deadlines", "Moderate pace", "Relaxed pace", "Self-directed pace"],
            "category": "likes"
        },
        
        # Dislikes (5 questions)
        {
            "question": "Which work situation would you avoid?",
            "options": ["High-stress environments", "Repetitive tasks", "Isolation from others", "Unclear expectations", "Micromanagement"],
            "category": "dislikes"
        },
        {
            "question": "What type of tasks do you find most draining?",
            "options": ["Administrative work", "Public speaking", "Detail-oriented tasks", "Physical labor", "Conflict resolution"],
            "category": "dislikes"
        },
        {
            "question": "Which work culture would you avoid?",
            "options": ["Highly competitive", "Very hierarchical", "Constantly changing", "Overly casual", "Extremely formal"],
            "category": "dislikes"
        },
        {
            "question": "What scheduling do you dislike most?",
            "options": ["Night shifts", "Weekend work", "Irregular hours", "Long commutes", "Extended travel"],
            "category": "dislikes"
        },
        {
            "question": "Which feedback style bothers you most?",
            "options": ["Harsh criticism", "Vague feedback", "Public criticism", "Delayed feedback", "No feedback at all"],
            "category": "dislikes"
        }
    ]

async def generate_career_suggestions(user_id: str, responses: Dict[str, str]) -> List[CareerSuggestion]:
    try:
        # Prepare responses for AI analysis
        response_summary = ""
        for question_id, answer in responses.items():
            question = await db.quiz_questions.find_one({"id": question_id})
            if question:
                response_summary += f"Q: {question['question']}\nA: {answer}\n\n"
        
        # Create LLM chat instance with unique session ID and randomness
        import random
        unique_session_id = f"career_analysis_{user_id}_{int(time.time())}_{random.randint(1000, 9999)}"
        
        # Add randomness to force different suggestions
        creativity_seeds = [
            "Think outside the box and suggest unconventional but fitting careers.",
            "Consider emerging careers and modern job roles that match this profile.",
            "Focus on unique career combinations that blend multiple interests.",
            "Explore niche specializations within broader career fields.",
            "Consider both traditional and innovative career paths."
        ]
        selected_seed = random.choice(creativity_seeds)
        
        chat = LlmChat(
            api_key=EMERGENT_LLM_KEY,
            session_id=unique_session_id,
            system_message=f"You are an expert career counselor AI. {selected_seed} Always provide completely different career recommendations for each analysis - never repeat the same careers."
        ).with_model("openai", "gpt-4o")
        
        # Add context from responses to force personalization
        interests_mentioned = []
        skills_mentioned = []
        for question_id, answer in responses.items():
            question = await db.quiz_questions.find_one({"id": question_id})
            if question:
                if question.get('category') == 'interests' and 'Technology' in answer:
                    interests_mentioned.append('Technology')
                elif question.get('category') == 'interests' and 'Creative' in answer:
                    interests_mentioned.append('Creative')
                elif question.get('category') == 'skills' and 'Expert' in answer:
                    skills_mentioned.append('Advanced Technical')
                elif question.get('category') == 'skills' and 'Leadership' in answer:
                    skills_mentioned.append('Leadership')
        
        context_hint = f"Focus on careers that align with: {', '.join(interests_mentioned + skills_mentioned)}" if interests_mentioned or skills_mentioned else "Consider diverse career options"
        
        prompt = f"""USER PROFILE ANALYSIS - Generate 3 UNIQUE career recommendations

QUIZ RESPONSES:
{response_summary}

PERSONALIZATION CONTEXT: {context_hint}

MANDATORY REQUIREMENTS:
1. Each career MUST be completely different (no overlapping job titles)
2. Match percentages MUST be different for each career
3. Base recommendations on SPECIFIC quiz answers above
4. Include diverse industries and roles

AVOID these common careers: Software Developer, Data Analyst, Project Manager, Business Analyst

OUTPUT FORMAT (JSON only, no markdown):
[
  {{
    "career_title": "Unique Career Title Based on Responses",
    "description": "Specific explanation connecting this career to their quiz answers...",
    "match_percentage": 87.0,
    "required_skills": ["Skill1", "Skill2", "Skill3", "Skill4", "Skill5"],
    "growth_potential": "High/Medium/Low - industry-specific reason",
    "average_salary": "$XX,000 - $XX,000"
  }},
  {{
    "career_title": "Second Different Career Title",
    "description": "Different reasoning based on different aspects of their responses...",
    "match_percentage": 79.0,
    "required_skills": ["DiffSkill1", "DiffSkill2", "DiffSkill3", "DiffSkill4", "DiffSkill5"],
    "growth_potential": "Different growth explanation",
    "average_salary": "$XX,000 - $XX,000"
  }},
  {{
    "career_title": "Third Distinct Career Option",
    "description": "Third unique match explanation...",
    "match_percentage": 71.0,
    "required_skills": ["Skill6", "Skill7", "Skill8", "Skill9", "Skill10"],
    "growth_potential": "Third growth assessment",
    "average_salary": "$XX,000 - $XX,000"
  }}
]"""

        user_message = UserMessage(text=prompt)
        ai_response = await chat.send_message(user_message)
        
        # Debug logging
        print(f"DEBUG: AI Response for user {user_id}: {ai_response[:500]}...")
        
        # Parse AI response with better error handling
        try:
            # Clean the response - remove any markdown formatting
            clean_response = ai_response.strip()
            if clean_response.startswith('```json'):
                clean_response = clean_response.replace('```json', '').replace('```', '').strip()
            elif clean_response.startswith('```'):
                clean_response = clean_response.replace('```', '').strip()
            
            suggestions_data = json.loads(clean_response)
            if not isinstance(suggestions_data, list):
                suggestions_data = [suggestions_data]
            
            print(f"DEBUG: Successfully parsed {len(suggestions_data)} AI suggestions")
            
        except (json.JSONDecodeError, ValueError, KeyError) as e:
            print(f"DEBUG: JSON parsing failed for user {user_id}: {str(e)}")
            print(f"DEBUG: Raw AI response: {ai_response}")
            
            # Try to extract suggestions manually if JSON parsing fails
            try:
                # Look for career titles in quotes
                import re
                career_matches = re.findall(r'"career_title":\s*"([^"]+)"', ai_response)
                if len(career_matches) >= 3:
                    print(f"DEBUG: Found career titles in response: {career_matches}")
                    # Use a more dynamic fallback based on detected careers
                    suggestions_data = [
                        {
                            "career_title": career_matches[0],
                            "description": f"AI-generated career recommendation based on your unique quiz responses for {career_matches[0]}.",
                            "match_percentage": 88.0,
                            "required_skills": ["Communication", "Problem Solving", "Adaptability", "Industry Knowledge", "Technical Skills"],
                            "growth_potential": "High - Growing demand in this field",
                            "average_salary": "$55,000 - $95,000"
                        },
                        {
                            "career_title": career_matches[1],
                            "description": f"Personalized recommendation for {career_matches[1]} based on your interests and skills profile.",
                            "match_percentage": 82.0,
                            "required_skills": ["Analytical Thinking", "Communication", "Leadership", "Project Management", "Domain Expertise"],
                            "growth_potential": "Medium to High - Stable career path with growth opportunities",
                            "average_salary": "$50,000 - $85,000"
                        },
                        {
                            "career_title": career_matches[2] if len(career_matches) > 2 else "Business Analyst",
                            "description": f"Career path recommendation for {career_matches[2] if len(career_matches) > 2 else 'Business Analysis'} tailored to your profile.",
                            "match_percentage": 76.0,
                            "required_skills": ["Critical Thinking", "Data Analysis", "Communication", "Business Acumen", "Technology Skills"],
                            "growth_potential": "Medium - Consistent demand across industries",
                            "average_salary": "$48,000 - $80,000"
                        }
                    ]
                    print("DEBUG: Using extracted career titles for fallback")
                else:
                    raise Exception("Could not extract career information")
            except:
                print("DEBUG: Using completely static fallback")
                # Complete fallback if all else fails
                suggestions_data = [
                {
                    "career_title": "Software Developer",
                    "description": "Design and develop software applications using various programming languages and frameworks.",
                    "match_percentage": 85.0,
                    "required_skills": ["Programming", "Problem Solving", "Logical Thinking", "Attention to Detail", "Continuous Learning"],
                    "growth_potential": "High - Technology sector continues to expand rapidly",
                    "average_salary": "$70,000 - $120,000"
                },
                {
                    "career_title": "Data Analyst",
                    "description": "Analyze complex data sets to help organizations make informed business decisions.",
                    "match_percentage": 78.0,
                    "required_skills": ["Data Analysis", "Statistics", "Excel/SQL", "Critical Thinking", "Communication"],
                    "growth_potential": "High - Data-driven decision making is increasingly important",
                    "average_salary": "$60,000 - $95,000"
                },
                {
                    "career_title": "Project Manager",
                    "description": "Plan, execute and oversee projects to ensure they are completed on time and within budget.",
                    "match_percentage": 72.0,
                    "required_skills": ["Leadership", "Organization", "Communication", "Risk Management", "Team Coordination"],
                    "growth_potential": "Medium - Steady demand across industries",
                    "average_salary": "$65,000 - $110,000"
                }
            ]
        
        # Validate suggestions are different
        career_titles = [s.get("career_title", "").lower() for s in suggestions_data[:3]]
        if len(set(career_titles)) < 3:
            print(f"DEBUG: AI generated duplicate careers: {career_titles}")
            # Force diversity if AI gave duplicates
            diverse_careers = [
                "UX/UI Designer", "Data Scientist", "Product Manager", "Marketing Specialist", 
                "Software Engineer", "Business Analyst", "Sales Manager", "Operations Manager",
                "Content Creator", "Financial Advisor", "HR Specialist", "Project Coordinator"
            ]
            import random
            selected_careers = random.sample(diverse_careers, 3)
            print(f"DEBUG: Using diverse fallback careers: {selected_careers}")
            
            suggestions_data = []
            for i, career in enumerate(selected_careers):
                suggestions_data.append({
                    "career_title": career,
                    "description": f"Based on your quiz responses, {career} matches your interests and skills profile. This career path aligns with your personality traits and work preferences.",
                    "match_percentage": 85.0 - (i * 5),  # Different percentages
                    "required_skills": ["Communication", "Problem Solving", "Critical Thinking", "Adaptability", "Industry Knowledge"],
                    "growth_potential": "High - Growing field with good opportunities",
                    "average_salary": "$55,000 - $95,000"
                })
        
        # Save career suggestions
        career_suggestions = []
        for suggestion in suggestions_data[:3]:  # Ensure only 3 suggestions
            career_suggestion = CareerSuggestion(
                user_id=user_id,
                career_title=suggestion.get("career_title", "Unknown Career"),
                description=suggestion.get("description", "Career description not available."),
                match_percentage=float(suggestion.get("match_percentage", 70.0)),
                required_skills=suggestion.get("required_skills", []),
                growth_potential=suggestion.get("growth_potential", "Medium"),
                average_salary=suggestion.get("average_salary", "$50,000 - $80,000")
            )
            career_suggestions.append(career_suggestion)
            await db.career_suggestions.insert_one(career_suggestion.dict())
        
        print(f"DEBUG: Final career suggestions for user {user_id}: {[s.career_title for s in career_suggestions]}")
        return career_suggestions
        
    except Exception:
        # Fallback career suggestions
        default_suggestions = [
            CareerSuggestion(
                user_id=user_id,
                career_title="Business Analyst",
                description="Analyze business processes and recommend improvements to enhance efficiency and profitability.",
                match_percentage=75.0,
                required_skills=["Analytical Thinking", "Communication", "Problem Solving", "Data Analysis", "Business Acumen"],
                growth_potential="High - Digital transformation drives demand",
                average_salary="$60,000 - $100,000"
            )
        ]
        
        for suggestion in default_suggestions:
            await db.career_suggestions.insert_one(suggestion.dict())
        
        return default_suggestions

async def generate_enhanced_career_suggestions(user_id: str, responses: Dict[str, str]) -> List[CareerSuggestion]:
    """Generate career suggestions with enhanced context from dynamic quiz responses"""
    try:
        # Analyze responses to build rich context
        context_analysis = await analyze_dynamic_responses(responses)
        
        # Prepare detailed response summary with context
        response_summary = ""
        for question_id, answer in responses.items():
            question = await db.quiz_questions.find_one({"id": question_id})
            if question:
                response_summary += f"Q: {question['question']}\nA: {answer}\n"
                if question.get('industry_context'):
                    response_summary += f"Context: {question['industry_context']}\n"
                response_summary += "\n"
        
        # Create LLM chat instance with unique session ID and enhanced context
        import random
        unique_session_id = f"enhanced_career_{user_id}_{int(time.time())}_{random.randint(1000, 9999)}"
        
        # Enhanced system message based on analysis
        system_message = f"""You are an expert career counselor with deep industry knowledge. 
        
        CONTEXT ANALYSIS:
        - Primary Interest Area: {context_analysis['primary_area']}
        - Key Strengths: {', '.join(context_analysis['strengths'])}
        - Work Style Preferences: {', '.join(context_analysis['work_style'])}
        - Industry Alignment: {context_analysis['industry_alignment']}
        
        Provide highly personalized, creative career recommendations that align with this specific profile."""
        
        chat = LlmChat(
            api_key=EMERGENT_LLM_KEY,
            session_id=unique_session_id,
            system_message=system_message
        ).with_model("openai", "gpt-4o")
        
        # Enhanced prompt with context
        prompt = f"""Based on this comprehensive career assessment, provide 3 HIGHLY PERSONALIZED career recommendations.

DETAILED ASSESSMENT RESULTS:
{response_summary}

ANALYSIS INSIGHTS:
- Primary Interest: {context_analysis['primary_area']}
- Strongest Skills: {', '.join(context_analysis['strengths'])}
- Preferred Work Style: {', '.join(context_analysis['work_style'])}
- Industry Fit: {context_analysis['industry_alignment']}

REQUIREMENTS:
1. Each career must be UNIQUE and specifically tailored to this profile
2. Include SPECIFIC reasons why each career matches their responses
3. Consider both traditional and emerging career paths
4. Match percentages should reflect actual fit (not generic)

RESPOND WITH VALID JSON:
[
  {{
    "career_title": "Highly Specific Career Title",
    "description": "Detailed explanation of why this career perfectly matches their specific responses and interests...",
    "match_percentage": 89.5,
    "required_skills": ["Specific skill based on responses", "Another relevant skill", "Third skill", "Fourth skill", "Fifth skill"],
    "growth_potential": "High/Medium/Low with specific industry reasoning",
    "average_salary": "$XX,000 - $XX,000"
  }}
]"""

        user_message = UserMessage(text=prompt)
        ai_response = await chat.send_message(user_message)
        
        # Debug logging
        print(f"DEBUG: Enhanced AI Response for user {user_id}: {ai_response[:300]}...")
        
        # Parse AI response with better error handling
        try:
            clean_response = ai_response.strip()
            if clean_response.startswith('```json'):
                clean_response = clean_response.replace('```json', '').replace('```', '').strip()
            elif clean_response.startswith('```'):
                clean_response = clean_response.replace('```', '').strip()
            
            suggestions_data = json.loads(clean_response)
            if not isinstance(suggestions_data, list):
                suggestions_data = [suggestions_data]
            
            print(f"DEBUG: Successfully parsed {len(suggestions_data)} enhanced AI suggestions")
            
        except (json.JSONDecodeError, ValueError, KeyError) as e:
            print(f"DEBUG: Enhanced JSON parsing failed: {str(e)}")
            
            # Create context-aware fallback suggestions
            suggestions_data = create_contextual_fallback_suggestions(context_analysis)
        
        # Validate and ensure diversity
        career_titles = [s.get("career_title", "").lower() for s in suggestions_data[:3]]
        if len(set(career_titles)) < 3:
            print(f"DEBUG: AI generated duplicate careers, using context-aware fallback")
            suggestions_data = create_contextual_fallback_suggestions(context_analysis)
        
        # Save career suggestions
        career_suggestions = []
        for suggestion in suggestions_data[:3]:
            career_suggestion = CareerSuggestion(
                user_id=user_id,
                career_title=suggestion.get("career_title", "Unknown Career"),
                description=suggestion.get("description", "Career description not available."),
                match_percentage=float(suggestion.get("match_percentage", 70.0)),
                required_skills=suggestion.get("required_skills", []),
                growth_potential=suggestion.get("growth_potential", "Medium"),
                average_salary=suggestion.get("average_salary", "$50,000 - $80,000")
            )
            career_suggestions.append(career_suggestion)
            await db.career_suggestions.insert_one(career_suggestion.dict())
        
        print(f"DEBUG: Final enhanced career suggestions for user {user_id}: {[s.career_title for s in career_suggestions]}")
        return career_suggestions
        
    except Exception as e:
        print(f"DEBUG: Enhanced career generation failed: {str(e)}")
        # Fallback to original method
        return await generate_career_suggestions(user_id, responses)

async def analyze_dynamic_responses(responses: Dict[str, str]) -> Dict[str, any]:
    """Analyze dynamic quiz responses to extract key insights"""
    
    analysis = {
        "primary_area": "general",
        "strengths": [],
        "work_style": [],
        "industry_alignment": "mixed"
    }
    
    # Analyze primary interest area
    starter_response = responses.get("starter_work_environment", "")
    if "tech" in starter_response.lower():
        analysis["primary_area"] = "technology"
        analysis["industry_alignment"] = "technology-focused"
    elif "business" in starter_response.lower():
        analysis["primary_area"] = "business"
        analysis["industry_alignment"] = "business-oriented"
    elif "creative" in starter_response.lower():
        analysis["primary_area"] = "creative"
        analysis["industry_alignment"] = "creative-focused"
    elif "people" in starter_response.lower():
        analysis["primary_area"] = "people-focused"
        analysis["industry_alignment"] = "people-centered"
    
    # Analyze specific strengths based on tech responses
    tech_area = responses.get("tech_software_area", "")
    if "UI/UX" in tech_area:
        analysis["strengths"].extend(["Design Thinking", "User Experience", "Visual Design"])
    elif "Coding" in tech_area:
        analysis["strengths"].extend(["Programming", "Problem Solving", "Technical Skills"])
    elif "Data Analysis" in tech_area:
        analysis["strengths"].extend(["Data Analysis", "Statistical Thinking", "Pattern Recognition"])
    elif "DevOps" in tech_area:
        analysis["strengths"].extend(["System Administration", "Infrastructure", "Automation"])
    
    # Analyze leadership and communication
    leadership = responses.get("leadership_style", "")
    if "Visionary" in leadership:
        analysis["strengths"].append("Strategic Vision")
    elif "Collaborative" in leadership:
        analysis["strengths"].append("Team Collaboration")
    elif "Analytical" in leadership:
        analysis["strengths"].append("Data-Driven Leadership")
    
    # Analyze work style preferences
    work_style = responses.get("tech_work_style", "") or responses.get("work_energy_pattern", "")
    if "Solo" in work_style:
        analysis["work_style"].append("Independent Work")
    elif "Collaborative" in work_style:
        analysis["work_style"].append("Team-Oriented")
    elif "Fast prototyping" in work_style:
        analysis["work_style"].append("Rapid Iteration")
    
    return analysis

def create_contextual_fallback_suggestions(context_analysis: Dict[str, any]) -> List[Dict]:
    """Create contextual fallback suggestions based on analysis"""
    
    primary_area = context_analysis["primary_area"]
    
    if primary_area == "technology":
        return [
            {
                "career_title": "Full-Stack Developer",
                "description": "Perfect match for your technology focus and coding interests. Build complete web applications from front-end to back-end.",
                "match_percentage": 87.0,
                "required_skills": ["JavaScript", "Python", "React", "Node.js", "Database Design"],
                "growth_potential": "High - Tech industry continues rapid expansion",
                "average_salary": "$75,000 - $130,000"
            },
            {
                "career_title": "UX/UI Designer",
                "description": "Ideal for combining your tech interest with creative problem-solving. Design user-friendly digital experiences.",
                "match_percentage": 83.0,
                "required_skills": ["Design Thinking", "Figma", "User Research", "Prototyping", "Visual Design"],
                "growth_potential": "High - Digital transformation driving demand",
                "average_salary": "$70,000 - $120,000"
            },
            {
                "career_title": "DevOps Engineer",
                "description": "Perfect for your tech focus and systematic approach. Bridge development and operations for efficient software delivery.",
                "match_percentage": 79.0,
                "required_skills": ["Cloud Platforms", "Docker", "CI/CD", "Monitoring", "Automation"],
                "growth_potential": "Very High - Critical for modern software development",
                "average_salary": "$85,000 - $150,000"
            }
        ]
    elif primary_area == "business":
        return [
            {
                "career_title": "Product Manager",
                "description": "Excellent fit for your business acumen and strategic thinking. Lead product development from conception to launch.",
                "match_percentage": 88.0,
                "required_skills": ["Strategic Planning", "Market Analysis", "Leadership", "Communication", "Data Analysis"],
                "growth_potential": "High - Growing demand in tech and traditional industries",
                "average_salary": "$85,000 - $140,000"
            },
            {
                "career_title": "Management Consultant",
                "description": "Perfect for your analytical and business-focused mindset. Help organizations solve complex business challenges.",
                "match_percentage": 84.0,
                "required_skills": ["Problem Solving", "Business Analysis", "Presentation", "Client Management", "Strategic Thinking"],
                "growth_potential": "High - Organizations need strategic guidance",
                "average_salary": "$80,000 - $150,000"
            },
            {
                "career_title": "Business Intelligence Analyst",
                "description": "Great match for your business interest and analytical approach. Turn data into actionable business insights.",
                "match_percentage": 80.0,
                "required_skills": ["Data Analysis", "SQL", "Business Intelligence Tools", "Reporting", "Statistics"],
                "growth_potential": "High - Data-driven decision making essential",
                "average_salary": "$65,000 - $110,000"
            }
        ]
    else:
        # Creative or people-focused fallback
        return [
            {
                "career_title": "Creative Director",
                "description": "Excellent match for your creative interests and leadership style. Guide creative projects and teams.",
                "match_percentage": 85.0,
                "required_skills": ["Creative Leadership", "Design Strategy", "Team Management", "Brand Development", "Visual Communication"],
                "growth_potential": "Medium to High - Creative industries evolving",
                "average_salary": "$70,000 - $120,000"
            },
            {
                "career_title": "Learning & Development Specialist",
                "description": "Perfect for your people focus and communication skills. Help others grow and develop professionally.",
                "match_percentage": 82.0,
                "required_skills": ["Training Design", "Communication", "Psychology", "E-Learning", "Assessment"],
                "growth_potential": "High - Organizations prioritizing employee development",
                "average_salary": "$55,000 - $95,000"
            },
            {
                "career_title": "Content Strategy Manager",
                "description": "Great fit for your creative and strategic thinking. Develop content strategies that engage audiences.",
                "match_percentage": 78.0,
                "required_skills": ["Content Strategy", "Writing", "Digital Marketing", "Analytics", "Brand Management"],
                "growth_potential": "High - Content marketing continues growing",
                "average_salary": "$60,000 - $100,000"
            }
        ]
        
    except Exception:
        # Fallback career suggestions
        default_suggestions = [
            CareerSuggestion(
                user_id=user_id,
                career_title="Business Analyst",
                description="Analyze business processes and recommend improvements to enhance efficiency and profitability.",
                match_percentage=75.0,
                required_skills=["Analytical Thinking", "Communication", "Problem Solving", "Data Analysis", "Business Acumen"],
                growth_potential="High - Digital transformation drives demand",
                average_salary="$60,000 - $100,000"
            ),
            CareerSuggestion(
                user_id=user_id,
                career_title="Marketing Specialist",
                description="Develop and implement marketing strategies to promote products and services effectively.",
                match_percentage=70.0,
                required_skills=["Creativity", "Communication", "Digital Marketing", "Analytics", "Strategic Thinking"],
                growth_potential="Medium - Evolving with digital platforms",
                average_salary="$45,000 - $85,000"
            ),
            CareerSuggestion(
                user_id=user_id,
                career_title="Operations Manager",
                description="Oversee daily operations and ensure organizational efficiency and productivity.",
                match_percentage=68.0,
                required_skills=["Leadership", "Organization", "Process Improvement", "Team Management", "Decision Making"],
                growth_potential="Medium - Consistent demand across industries",
                average_salary="$55,000 - $95,000"
            )
        ]
        
        for suggestion in default_suggestions:
            await db.career_suggestions.insert_one(suggestion.dict())
        
        return default_suggestions

async def generate_skill_gap_analysis(user_id: str, career_title: str, responses: Dict[str, str]) -> SkillGapAnalysis:
    # Get career suggestion
    career_suggestion = await db.career_suggestions.find_one({
        "user_id": user_id,
        "career_title": career_title
    })
    
    if not career_suggestion:
        raise HTTPException(status_code=404, detail="Career suggestion not found")
    
    required_skills = career_suggestion["required_skills"]
    
    # Analyze user's current skills based on quiz responses
    existing_skills = []
    skill_questions = await db.quiz_questions.find({"category": "skills"}).to_list(length=None)
    
    for question in skill_questions:
        user_response = responses.get(question["id"])
        if user_response in ["Excellent", "Good", "Very strong", "Strong", "Expert level", "Advanced"]:
            # Extract skill from question
            if "communication" in question["question"].lower():
                existing_skills.append("Communication")
            elif "technology" in question["question"].lower():
                existing_skills.append("Technology")
            elif "analytical" in question["question"].lower():
                existing_skills.append("Analytical Thinking")
            elif "leadership" in question["question"].lower():
                existing_skills.append("Leadership")
            elif "creative" in question["question"].lower():
                existing_skills.append("Creativity")
    
    # Calculate missing skills
    missing_skills = [skill for skill in required_skills if skill not in existing_skills]
    
    # Recommend courses for missing skills
    recommended_courses = []
    for skill in missing_skills:
        courses = get_recommended_courses(skill)
        recommended_courses.extend(courses)
    
    analysis = SkillGapAnalysis(
        user_id=user_id,
        career_title=career_title,
        missing_skills=missing_skills,
        existing_skills=existing_skills,
        recommended_courses=recommended_courses
    )
    
    await db.skill_gap_analyses.insert_one(analysis.dict())
    return analysis

def get_recommended_courses(skill: str) -> List[Dict[str, str]]:
    course_recommendations = {
        "Programming": [
            {"title": "Complete Python Bootcamp From Zero to Hero", "provider": "Udemy", "duration": "22 hours", "url": "https://www.udemy.com/course/complete-python-bootcamp/"},
            {"title": "JavaScript Algorithms and Data Structures", "provider": "freeCodeCamp", "duration": "300 hours", "url": "https://www.freecodecamp.org/learn/javascript-algorithms-and-data-structures/"},
            {"title": "CS50's Introduction to Computer Science", "provider": "edX", "duration": "12 weeks", "url": "https://www.edx.org/course/introduction-computer-science-harvardx-cs50x"}
        ],
        "Data Analysis": [
            {"title": "Google Data Analytics Professional Certificate", "provider": "Coursera", "duration": "6 months", "url": "https://www.coursera.org/professional-certificates/google-data-analytics"},
            {"title": "Python for Data Science and Machine Learning", "provider": "Udemy", "duration": "25 hours", "url": "https://www.udemy.com/course/python-for-data-science-and-machine-learning-bootcamp/"},
            {"title": "Data Analysis with Python", "provider": "freeCodeCamp", "duration": "10 hours", "url": "https://www.freecodecamp.org/learn/data-analysis-with-python/"}
        ],
        "Communication": [
            {"title": "Improve Your English Communication Skills", "provider": "Coursera", "duration": "6 weeks", "url": "https://www.coursera.org/specializations/improve-english"},
            {"title": "The Complete Communication Skills Master Class", "provider": "Udemy", "duration": "23 hours", "url": "https://www.udemy.com/course/the-complete-communication-skills-master-class-for-life/"},
            {"title": "Professional Communication", "provider": "LinkedIn Learning", "duration": "2 hours", "url": "https://www.linkedin.com/learning/business-communication-foundations"}
        ],
        "Leadership": [
            {"title": "Leadership and Management Certificate", "provider": "Coursera", "duration": "4 months", "url": "https://www.coursera.org/professional-certificates/leadership-management"},
            {"title": "Leadership: Practical Leadership Skills", "provider": "Udemy", "duration": "2 hours", "url": "https://www.udemy.com/course/leadership-practical-leadership-skills/"},
            {"title": "Strategic Leadership and Management", "provider": "edX", "duration": "8 weeks", "url": "https://www.edx.org/course/strategic-leadership-and-management"}
        ],
        "Digital Marketing": [
            {"title": "Google Digital Marketing & E-commerce Certificate", "provider": "Coursera", "duration": "6 months", "url": "https://www.coursera.org/professional-certificates/google-digital-marketing-ecommerce"},
            {"title": "Digital Marketing Complete Course", "provider": "Udemy", "duration": "23 hours", "url": "https://www.udemy.com/course/learn-digital-marketing-course/"},
            {"title": "HubSpot Content Marketing Course", "provider": "HubSpot Academy", "duration": "5 hours", "url": "https://academy.hubspot.com/courses/content-marketing"}
        ],
        "Project Management": [
            {"title": "Google Project Management Certificate", "provider": "Coursera", "duration": "6 months", "url": "https://www.coursera.org/professional-certificates/google-project-management"},
            {"title": "PMP Certification Training", "provider": "Udemy", "duration": "35 hours", "url": "https://www.udemy.com/course/pmp-pmbok6-35-pdus/"},
            {"title": "Introduction to Project Management", "provider": "edX", "duration": "6 weeks", "url": "https://www.edx.org/course/introduction-to-project-management"}
        ],
        "Analytical Thinking": [
            {"title": "Critical Thinking Skills for University Success", "provider": "Coursera", "duration": "4 weeks", "url": "https://www.coursera.org/learn/critical-thinking-skills"},
            {"title": "Problem Solving and Critical Thinking", "provider": "LinkedIn Learning", "duration": "1 hour", "url": "https://www.linkedin.com/learning/problem-solving-and-critical-thinking"},
            {"title": "Analytical Thinking for Problem Solving", "provider": "Udemy", "duration": "3 hours", "url": "https://www.udemy.com/course/analytical-thinking/"}
        ],
        "Technology": [
            {"title": "Google IT Support Professional Certificate", "provider": "Coursera", "duration": "6 months", "url": "https://www.coursera.org/professional-certificates/google-it-support"},
            {"title": "CompTIA A+ Complete Course", "provider": "Udemy", "duration": "19 hours", "url": "https://www.udemy.com/course/new-comptia-a-2019-certification-1001-the-total-course/"},
            {"title": "Introduction to Cloud Computing", "provider": "edX", "duration": "4 weeks", "url": "https://www.edx.org/course/introduction-to-cloud-computing"}
        ],
        "Creativity": [
            {"title": "Adobe Creative Suite Masterclass", "provider": "Udemy", "duration": "30 hours", "url": "https://www.udemy.com/course/adobe-cc-masterclass-photoshop-illustrator-indesign-and-more/"},
            {"title": "Creative Thinking Techniques", "provider": "LinkedIn Learning", "duration": "2 hours", "url": "https://www.linkedin.com/learning/creative-thinking-techniques"},
            {"title": "Design Thinking for Innovation", "provider": "Coursera", "duration": "4 weeks", "url": "https://www.coursera.org/learn/uva-darden-design-thinking-innovation"}
        ]
    }
    
    return course_recommendations.get(skill, [
        {"title": f"Introduction to {skill}", "provider": "Coursera", "duration": "4-6 weeks", "url": f"https://www.coursera.org/search?query={skill.replace(' ', '%20')}"},
        {"title": f"{skill} Fundamentals", "provider": "Udemy", "duration": "10-20 hours", "url": f"https://www.udemy.com/courses/search/?q={skill.replace(' ', '+')}"}
    ])

async def extract_user_skills(user_id: str) -> List[str]:
    quiz_response = await db.quiz_responses.find_one({"user_id": user_id})
    if not quiz_response:
        return []
    
    skills = []
    skill_questions = await db.quiz_questions.find({"category": "skills"}).to_list(length=None)
    
    for question in skill_questions:
        user_response = quiz_response["responses"].get(question["id"])
        if user_response in ["Excellent", "Good", "Very strong", "Strong", "Expert level", "Advanced"]:
            if "communication" in question["question"].lower():
                skills.append("Communication")
            elif "technology" in question["question"].lower():
                skills.append("Technology")
            elif "analytical" in question["question"].lower():
                skills.append("Analytical Thinking")
            elif "leadership" in question["question"].lower():
                skills.append("Leadership")
            elif "creative" in question["question"].lower():
                skills.append("Creativity")
    
    return skills

# Career Roadmap endpoints
@api_router.post("/career/roadmap/generate")
async def generate_career_roadmap(career_title: str, request: Request):
    user = await get_current_user(request)
    if not user:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    # Get user's quiz responses
    quiz_response = await db.quiz_responses.find_one({"user_id": user.id})
    if not quiz_response:
        raise HTTPException(status_code=404, detail="Quiz not completed")
    
    # Generate detailed career roadmap using AI
    roadmap = await generate_detailed_career_roadmap(user.id, career_title, quiz_response["responses"])
    
    return roadmap

@api_router.get("/career/roadmap")
async def get_career_roadmap(request: Request):
    user = await get_current_user(request)
    if not user:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    roadmap = await db.career_roadmaps.find_one({"user_id": user.id})
    if not roadmap:
        raise HTTPException(status_code=404, detail="Career roadmap not found")
    
    return CareerRoadmap(**roadmap)

@api_router.post("/career/roadmap/book-expert")
async def book_expert_consultation(consultation_data: dict, request: Request):
    user = await get_current_user(request)
    if not user:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    # This would integrate with a booking system
    # For now, return a mock response
    return {
        "message": "Expert consultation booking request received",
        "booking_id": str(uuid.uuid4()),
        "status": "pending_confirmation",
        "expert_will_contact": "within 24 hours",
        "consultation_fee": "$99 for 60 minutes"
    }

async def generate_detailed_career_roadmap(user_id: str, career_title: str, responses: Dict[str, str]) -> CareerRoadmap:
    try:
        # Prepare responses for AI analysis
        response_summary = ""
        for question_id, answer in responses.items():
            question = await db.quiz_questions.find_one({"id": question_id})
            if question:
                response_summary += f"Q: {question['question']}\nA: {answer}\n\n"
        
        # Create LLM chat instance with unique session ID
        unique_session_id = f"roadmap_analysis_{user_id}_{int(time.time())}"
        chat = LlmChat(
            api_key=EMERGENT_LLM_KEY,
            session_id=unique_session_id,
            system_message="You are a senior career strategist and mentor. Provide detailed, actionable career roadmaps with specific milestones, timelines, and industry insights."
        ).with_model("openai", "gpt-4o")
        
        prompt = f"""Create a comprehensive career roadmap for someone pursuing a career as a {career_title}. Based on their quiz responses below, provide a detailed analysis and actionable plan.

QUIZ RESPONSES:
{response_summary}

Please provide a detailed career roadmap with:

1. **Detailed Analysis**: 3-4 paragraphs analyzing their profile and fit for {career_title}
2. **Strengths**: List their top 5-7 strengths based on responses
3. **Areas for Improvement**: List 3-5 specific areas they should develop
4. **Career Milestones**: 6-8 specific milestones with timeframes (short-term: 0-6 months, medium-term: 6-18 months, long-term: 2-5 years)
5. **Recommended Timeline**: Overall timeline to achieve career goals
6. **Industry Insights**: Current market trends, opportunities, challenges in this field
7. **Networking Suggestions**: Specific ways to build professional network in this industry

Format as JSON:
{{
  "detailed_analysis": "Comprehensive analysis...",
  "strengths": ["Strength 1", "Strength 2", ...],
  "areas_for_improvement": ["Area 1", "Area 2", ...],
  "career_milestones": [
    {{"milestone": "Specific goal", "timeframe": "0-6 months", "description": "What to do"}},
    ...
  ],
  "recommended_timeline": "Overall timeline summary",
  "industry_insights": "Market trends and insights...",
  "networking_suggestions": ["Suggestion 1", "Suggestion 2", ...]
}}"""

        user_message = UserMessage(text=prompt)
        ai_response = await chat.send_message(user_message)
        
        # Parse AI response
        try:
            roadmap_data = json.loads(ai_response)
        except (json.JSONDecodeError, ValueError, KeyError):
            # Fallback roadmap
            roadmap_data = {
                "detailed_analysis": f"Based on your quiz responses, you show strong potential for a career as a {career_title}. Your interests and skills align well with the requirements of this field.",
                "strengths": ["Problem-solving skills", "Communication abilities", "Adaptability", "Learning mindset"],
                "areas_for_improvement": ["Technical skills", "Industry knowledge", "Professional network"],
                "career_milestones": [
                    {"milestone": "Complete relevant certification", "timeframe": "0-3 months", "description": "Gain foundational knowledge"},
                    {"milestone": "Build portfolio projects", "timeframe": "3-6 months", "description": "Demonstrate practical skills"},
                    {"milestone": "Secure entry-level position", "timeframe": "6-12 months", "description": "Start professional career"},
                    {"milestone": "Develop specialized expertise", "timeframe": "1-2 years", "description": "Focus on specific area"},
                    {"milestone": "Take on leadership responsibilities", "timeframe": "2-3 years", "description": "Advance to senior roles"}
                ],
                "recommended_timeline": "2-3 years to establish yourself professionally in this field",
                "industry_insights": f"The {career_title} field is experiencing growth with opportunities for those who stay current with industry trends.",
                "networking_suggestions": ["Join professional associations", "Attend industry conferences", "Connect with professionals on LinkedIn"]
            }
        
        # Save career roadmap
        roadmap = CareerRoadmap(
            user_id=user_id,
            detailed_analysis=roadmap_data.get("detailed_analysis", ""),
            strengths=roadmap_data.get("strengths", []),
            areas_for_improvement=roadmap_data.get("areas_for_improvement", []),
            career_milestones=roadmap_data.get("career_milestones", []),
            recommended_timeline=roadmap_data.get("recommended_timeline", ""),
            industry_insights=roadmap_data.get("industry_insights", ""),
            networking_suggestions=roadmap_data.get("networking_suggestions", [])
        )
        
        # Remove existing roadmap and save new one
        await db.career_roadmaps.delete_one({"user_id": user_id})
        await db.career_roadmaps.insert_one(roadmap.dict())
        
        return roadmap
        
    except Exception:
        # Fallback roadmap
        roadmap = CareerRoadmap(
            user_id=user_id,
            detailed_analysis=f"This comprehensive roadmap will help you navigate your path to becoming a successful {career_title}.",
            strengths=["Analytical thinking", "Communication skills", "Problem-solving ability"],
            areas_for_improvement=["Industry-specific knowledge", "Technical skills", "Professional network"],
            career_milestones=[
                {"milestone": "Complete foundational learning", "timeframe": "0-6 months", "description": "Build core knowledge and skills"},
                {"milestone": "Gain practical experience", "timeframe": "6-12 months", "description": "Apply skills through projects or internships"},
                {"milestone": "Secure professional role", "timeframe": "12-18 months", "description": "Transition to full-time position"}
            ],
            recommended_timeline="18-24 months to establish a strong foundation in this career",
            industry_insights=f"The {career_title} field offers good growth opportunities for dedicated professionals.",
            networking_suggestions=["Join professional associations", "Attend industry events", "Build LinkedIn presence"]
        )
        
        await db.career_roadmaps.delete_one({"user_id": user_id})
        await db.career_roadmaps.insert_one(roadmap.dict())
        
        return roadmap

# User profile endpoint
@api_router.get("/profile")
async def get_user_profile(request: Request):
    user = await get_current_user(request)
    if not user:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    # Get quiz completion status
    quiz_response = await db.quiz_responses.find_one({"user_id": user.id})
    
    # Get career suggestions
    career_suggestions = await db.career_suggestions.find({"user_id": user.id}).to_list(length=None)
    
    profile_data = {
        "user": user,
        "quiz_completed": bool(quiz_response),
        "career_suggestions_count": len(career_suggestions),
        "skills": await extract_user_skills(user.id) if quiz_response else []
    }
    
    return profile_data

@api_router.put("/profile/role")
async def update_user_role(role_data: dict, request: Request):
    user = await get_current_user(request)
    if not user:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    role = role_data.get("role")
    if role not in ["student", "employer"]:
        raise HTTPException(status_code=400, detail="Invalid role")
    
    await db.users.update_one(
        {"id": user.id},
        {"$set": {"role": role}}
    )
    
    return {"message": "Role updated successfully"}

# Test endpoint for AI functionality
@api_router.get("/test/ai")
async def test_ai_connection():
    try:
        chat = LlmChat(
            api_key=EMERGENT_LLM_KEY,
            session_id=f"test_{int(time.time())}",
            system_message="You are a helpful assistant."
        ).with_model("openai", "gpt-4o")
        
        user_message = UserMessage(text="Respond with exactly: 'AI is working correctly'")
        response = await chat.send_message(user_message)
        
        return {
            "status": "success",
            "ai_response": response,
            "key_available": bool(EMERGENT_LLM_KEY)
        }
    except Exception as e:
        return {
            "status": "error",
            "error": str(e),
            "key_available": bool(EMERGENT_LLM_KEY)
        }

# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
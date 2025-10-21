from fastapi import FastAPI, HTTPException, UploadFile, File
from pydantic import BaseModel
import openai
import os
from dotenv import load_dotenv
import logging
from typing import Optional, Dict, Any, List
import uvicorn
from datetime import datetime
import uuid
from enum import Enum
import PyPDF2
import io

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="VC Recruiter Outreach Assistant API",
    description="API for helping VC recruiters draft personalized outreach messages to potential hires",
    version="1.0.0"
)

# Configure OpenAI client (lazy initialization to avoid import errors)
_openai_client = None

def get_openai_client():
    """Get OpenAI client instance with lazy initialization"""
    global _openai_client
    if _openai_client is None:
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise ValueError("OpenAI API key not configured. Please set OPENAI_API_KEY environment variable.")
        try:
            _openai_client = openai.OpenAI(api_key=api_key)
        except Exception as e:
            logger.error(f"Error initializing OpenAI client: {str(e)}")
            # Fallback to older API if new client fails
            openai.api_key = api_key
            _openai_client = "legacy"
    return _openai_client


class MessageRole(str, Enum):
    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"

# Pydantic models
class ChatMessage(BaseModel):
    role: MessageRole
    content: str
    timestamp: datetime = datetime.now()

class ConversationContext(BaseModel):
    session_id: str
    messages: List[ChatMessage] = []
    current_job_description: Optional[str] = None
    current_candidate_info: Optional[Dict[str, Any]] = None
    created_at: datetime = datetime.now()
    updated_at: datetime = datetime.now()

class ChatRequest(BaseModel):
    message: str
    session_id: Optional[str] = None

class JobDescriptionRequest(BaseModel):
    job_description: str


class ChatResponse(BaseModel):
    success: bool
    message: str
    session_id: str
    suggestions: Optional[List[str]] = None
    error: Optional[str] = None

# Legacy models for backward compatibility
class MessageRequest(BaseModel):
    job_description: str

class PDFUploadResponse(BaseModel):
    success: bool
    message: str
    session_id: Optional[str] = None
    extracted_text: Optional[str] = None
    profile_summary: Optional[str] = None
    error: Optional[str] = None


# Global conversation storage (in production, use Redis or database)
conversation_sessions: Dict[str, ConversationContext] = {}

# Single global session for simplicity
GLOBAL_SESSION_ID = "global_session"
global_conversation_context = ConversationContext(session_id=GLOBAL_SESSION_ID)

# Utility functions


def extract_text_from_pdf(pdf_file: UploadFile) -> str:
    """Extract text content from uploaded PDF file"""
    try:
        # Read the PDF file content
        pdf_content = pdf_file.file.read()
        
        # Create a PDF reader object
        pdf_reader = PyPDF2.PdfReader(io.BytesIO(pdf_content))
        
        # Extract text from all pages
        extracted_text = ""
        for page_num in range(len(pdf_reader.pages)):
            page = pdf_reader.pages[page_num]
            extracted_text += page.extract_text() + "\n"
        
        logger.info(f"Successfully extracted {len(extracted_text)} characters from PDF")
        return extracted_text.strip()
        
    except Exception as e:
        logger.error(f"Error extracting text from PDF: {str(e)}")
        raise HTTPException(
            status_code=400,
            detail=f"Failed to extract text from PDF: {str(e)}"
        )

def analyze_linkedin_profile_pdf(extracted_text: str, job_description: str = None) -> Dict[str, str]:
    """Analyze LinkedIn profile text and generate personalized outreach message"""
    try:
        prompt = f"""
You are a professional recruiter analyzing a LinkedIn profile from PDF text. Extract key information and create a personalized outreach message.

LinkedIn Profile Text:
{extracted_text}

{f"Job Description Context: {job_description}" if job_description else ""}

            Please provide a structured analysis in this format:

            PROFILE_SUMMARY:
            [Extract key information: name, current role, company, location, key skills, experience highlights]

            Focus on extracting comprehensive profile information that can be used later for personalized outreach messages.
"""

        client = get_openai_client()
        if client == "legacy":
            response = openai.ChatCompletion.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": "You are a professional recruiter expert at analyzing LinkedIn profiles and creating personalized outreach messages."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=1000,
                temperature=0.7
            )
            ai_response = response.choices[0].message.content.strip()
        else:
            response = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": "You are a professional recruiter expert at analyzing LinkedIn profiles and creating personalized outreach messages."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=1000,
                temperature=0.7
            )
            ai_response = response.choices[0].message.content
        
        # Parse the response
        profile_summary = ""
        
        lines = ai_response.split('\n')
        current_section = None
        
        for line in lines:
            line = line.strip()
            if line.startswith('PROFILE_SUMMARY:') or line.startswith('**PROFILE_SUMMARY:**'):
                current_section = 'profile'
                profile_summary = line.replace('PROFILE_SUMMARY:', '').replace('**PROFILE_SUMMARY:**', '').strip()
            elif current_section == 'profile' and line and not line.startswith('---'):
                profile_summary += " " + line
        
        return {
            "profile_summary": profile_summary.strip()
        }
        
    except Exception as e:
        logger.error(f"Error analyzing LinkedIn profile: {str(e)}")
        return {
            "profile_summary": "Profile analysis failed",
            "personalized_message": "Unable to generate personalized message"
        }

def get_or_create_session(session_id: Optional[str]) -> str:
    """Always return the global session ID for simplicity"""
    return GLOBAL_SESSION_ID

def update_conversation_context(session_id: str, user_message: str, assistant_response: str):
    """Update conversation context with new messages"""
    global_conversation_context.messages.append(ChatMessage(role=MessageRole.USER, content=user_message))
    global_conversation_context.messages.append(ChatMessage(role=MessageRole.ASSISTANT, content=assistant_response))
    global_conversation_context.updated_at = datetime.now()

def generate_outreach_template(job_description: str, candidate_info: Dict[str, Any] = None) -> str:
    """Generate a personalized outreach template based on job description using proven successful patterns"""
    try:
        # If we have candidate info from PDF analysis, use it for personalization
        if candidate_info and candidate_info.get("profile_summary"):
            logger.info(f"Using personalized template with candidate info: {candidate_info.get('profile_summary', '')[:100]}...")
            prompt = f"""
You are a VC recruiter creating a personalized outreach message using proven successful patterns. Use the "timing + referrals" approach that has shown the highest response rates.

Job Description:
{job_description}

Candidate Profile Information:
{candidate_info.get("profile_summary", "")}

Create a personalized outreach message using this proven structure:

1. **Opening with timing flexibility**: Start by acknowledging timing might not be right
2. **Ask for referrals upfront**: Include referral request in the first paragraph
3. **Position as networking**: Frame as connecting/networking rather than just job sharing
4. **Include credibility markers**: Mention Andrew Ng/DeepLearning.AI collaboration
5. **Specific technical details**: Include Voice Stack, AI-powered avatars, etc.
6. **Clear role requirements**: Technical fluency, 0→1 experience, founder mindset
7. **Easy next steps**: Include Calendly link and contact person
8. **Professional but warm tone**: Be helpful and networking-focused
9. **Personalize based on profile**: Reference specific details from their background

Key elements to include:
- "If the timing isn't right or it's not something you're interested in, I completely understand"
- "I believe it's always valuable to connect and network"
- "Please feel free to share any referrals with us if someone in your network might be a good fit"
- Andrew Ng's DeepLearning.AI collaboration
- Voice Stack technology
- AI-powered, voice-enabled avatars
- Specific role requirements from the job description
- Calendly link and contact person (Linda Lee)
- Personal references to their specific background and experience

Generate a compelling, personalized outreach message following this proven template structure:
"""
        else:
            logger.info("Using generic template - no candidate info available")
            # Fallback to generic template if no candidate info
            prompt = f"""
You are a VC recruiter creating outreach messages based on proven successful templates. Use the "timing + referrals" approach that has shown the highest response rates.

Job Description:
{job_description}

Create an outreach message using this proven structure:

1. **Opening with timing flexibility**: Start by acknowledging timing might not be right
2. **Ask for referrals upfront**: Include referral request in the first paragraph
3. **Position as networking**: Frame as connecting/networking rather than just job sharing
4. **Include credibility markers**: Mention Andrew Ng/DeepLearning.AI collaboration
5. **Specific technical details**: Include Voice Stack, AI-powered avatars, etc.
6. **Clear role requirements**: Technical fluency, 0→1 experience, founder mindset
7. **Easy next steps**: Include Calendly link and contact person
8. **Professional but warm tone**: Be helpful and networking-focused

Key elements to include:
- "If the timing isn't right or it's not something you're interested in, I completely understand"
- "I believe it's always valuable to connect and network"
- "Please feel free to share any referrals with us if someone in your network might be a good fit"
- Andrew Ng's DeepLearning.AI collaboration
- Voice Stack technology
- AI-powered, voice-enabled avatars
- Specific role requirements from the job description
- Calendly link and contact person (Linda Lee)

Generate a compelling outreach message following this proven template structure:
"""

        client = get_openai_client()
        if client == "legacy":
            # Use legacy API
            response = openai.ChatCompletion.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": "You are a professional VC recruiter creating outreach templates based on proven successful patterns. Use the timing + referrals approach that gets the best response rates."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=500,
                temperature=0.7
            )
            return response.choices[0].message.content.strip()
        else:
            # Use new API
            response = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": "You are a professional VC recruiter creating outreach templates based on proven successful patterns. Use the timing + referrals approach that gets the best response rates."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=500,
                temperature=0.7
            )
            return response.choices[0].message.content
        
    except Exception as e:
        logger.error(f"Error generating outreach template: {str(e)}")
        return f"""Hi [Candidate's Name],

I'm reaching out about a unique opportunity that might align well with your background. If the timing isn't right or it's not something you're interested in, I completely understand. In any case, I believe it's always valuable to connect and network. Also, please feel free to share any referrals with us if someone in your network might be a good fit.

We're currently looking for a CEO to lead RealAvatar. RealAvatar is building AI-powered, voice-enabled avatars designed to scale authentic human connection. In collaboration with Andrew Ng's DeepLearning.AI, we've developed a proprietary Voice Stack that enables natural interaction with digital versions of world-class thinkers, educators, and mentors.

This role is ideal for someone who combines:
* Deep technical fluency in generative AI (especially LLMs and voice interfaces).
* Strong product intuition with 0→1 execution experience in consumer-facing applications.
* Strategic thinking and a founder mindset—comfortable with ambiguity, iteration, and speed.

If this sparks interest, I'd be happy to connect you with our Talent Partner, Linda Lee. You can book a time with her here:
https://calendly.com/linda-317/gettingtoknowyou

Here's the job posting for your review: [Job Description Link]

Warm regards,
[Your Name]"""

def generate_conversational_response(message: str, context: ConversationContext) -> str:
    """Generate appropriate response based on context"""
    try:
        # Use AI to detect if user wants a template
        if context.current_job_description:
            template_detection_prompt = f"""
Analyze this user message and determine if they want an outreach message template:

User message: "{message}"

Respond with ONLY "YES" if they want a template/outreach message, or "NO" if they want something else.

Examples that should be "YES":
- "Generate a template for a message I can send to a candidate"
- "Help me write an outreach message"
- "Create a message I can send to potential hires"
- "Draft something I can send to candidates"
- "What should I say when reaching out to someone?"

Examples that should be "NO":
- "How do I follow up with a candidate?"
- "What questions should I ask in an interview?"
- "Tell me about recruitment best practices"
- "How do I evaluate candidates?"
"""

            client = get_openai_client()
            if client == "legacy":
                response = openai.ChatCompletion.create(
                    model="gpt-4o-mini",
                    messages=[
                        {"role": "system", "content": "You are a helpful assistant that detects user intent. Respond with only YES or NO."},
                        {"role": "user", "content": template_detection_prompt}
                    ],
                    max_tokens=10,
                    temperature=0.1
                )
                template_intent = response.choices[0].message.content.strip().upper()
            else:
                response = client.chat.completions.create(
                    model="gpt-4o-mini",
                    messages=[
                        {"role": "system", "content": "You are a helpful assistant that detects user intent. Respond with only YES or NO."},
                        {"role": "user", "content": template_detection_prompt}
                    ],
                    max_tokens=10,
                    temperature=0.1
                )
                template_intent = response.choices[0].message.content.upper()
            
            if template_intent == "YES":
                logger.info("AI detected template request, using proven approach")
                logger.info(f"Current candidate info: {context.current_candidate_info}")
                return generate_outreach_template(context.current_job_description, context.current_candidate_info)
        
        # Build context for the conversation
        context_info = ""
        if context.current_job_description:
            context_info += f"\nCurrent job description: {context.current_job_description}"
            logger.info(f"Using job description in response: {context.current_job_description[:100]}...")
        else:
            logger.info("No job description available for this session")
        if context.current_candidate_info:
            context_info += f"\nCurrent candidate info: {context.current_candidate_info}"
        
        # Get recent conversation history (last 6 messages)
        recent_messages = context.messages[-6:] if context.messages else []
        conversation_history = ""
        for msg in recent_messages:
            conversation_history += f"\n{msg.role.value}: {msg.content}"
        
        prompt = f"""
You are a VC recruiter assistant helping recruiters with various recruitment tasks. You can help with:

1. Drafting personalized outreach messages using proven successful patterns
2. Providing recruitment strategy advice
3. Helping with interview preparation from the recruiter's perspective
4. Suggesting follow-up strategies for candidate engagement
5. General recruitment guidance and best practices


User's current message: {message}
{context_info}
{conversation_history}

IMPORTANT: 
- If the user asks for outreach templates or message help, then use the proven "timing + referrals" approach
- If the user asks general questions (like "is this working?"), respond naturally and helpfully
- If a job description is provided, reference it when relevant
- Always remember: The user is a RECRUITER looking to hire talent

Respond naturally to what the user is asking for. Don't force outreach templates unless specifically requested.
"""
        
        client = get_openai_client()
        if client == "legacy":
            # Use legacy API
            response = openai.ChatCompletion.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": "You are a professional VC recruiter assistant. You help recruiters draft personalized outreach messages using proven successful patterns, particularly the 'timing + referrals' approach that has shown the highest response rates."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=500,
                temperature=0.7
            )
            return response.choices[0].message.content.strip()
        else:
            # Use new API
            response = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": "You are a professional VC recruiter assistant. You help recruiters draft personalized outreach messages using proven successful patterns, particularly the 'timing + referrals' approach that has shown the highest response rates."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=500,
                temperature=0.7
            )
            return response.choices[0].message.content
        
    except Exception as e:
        logger.error(f"Error generating conversational response: {str(e)}")
        return "I apologize, but I'm having trouble processing your request right now. Could you please try again?"

def generate_suggestions(context: ConversationContext) -> List[str]:
    """Generate helpful suggestions based on context"""
    suggestions = [
        "Help me draft an outreach message",
        "Suggest ways to position the role to make it more appealing",
        "Help with follow-up strategies for candidate engagement",
        "Help evaluate candidate fit and personalize outreach accordingly",
        "Recommend approaches for reaching out to passive candidates"
    ]
    
    # If we have candidate info, add more specific suggestions
    if context.current_candidate_info and context.current_candidate_info.get("profile_summary"):
        suggestions = [
            "Generate a personalized outreach message using the LinkedIn profile",
            "Help me tailor the message to their specific background",
            "Suggest how to reference their experience in the outreach",
            "Help me position the role based on their career path",
            "Recommend ways to make the connection more personal"
        ]
    
    return suggestions







@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "VC Recruiter Outreach Assistant API",
        "version": "1.0.0",
        "status": "running",
        "description": "Helping recruiters draft personalized outreach messages to potential hires"
    }

@app.post("/upload-pdf", response_model=PDFUploadResponse)
async def upload_pdf(
    file: UploadFile = File(...),
    session_id: Optional[str] = None,
    job_description: Optional[str] = None
):
    """Upload and analyze LinkedIn profile PDF"""
    try:
        # Validate file type
        if not file.filename.lower().endswith('.pdf'):
            raise HTTPException(
                status_code=400,
                detail="Only PDF files are allowed"
            )
        
        # Get or create session
        session_id = get_or_create_session(session_id)
        context = global_conversation_context
        
        # Use job description from session if not provided
        if not job_description and context.current_job_description:
            job_description = context.current_job_description
        
        # Extract text from PDF
        extracted_text = extract_text_from_pdf(file)
        
        if not extracted_text.strip():
            raise HTTPException(
                status_code=400,
                detail="No text could be extracted from the PDF"
            )
        
        # Analyze the LinkedIn profile and generate personalized message
        analysis_result = analyze_linkedin_profile_pdf(extracted_text, job_description)
        
        # Store candidate info in context
        context.current_candidate_info = {
            "extracted_text": extracted_text,
            "profile_summary": analysis_result["profile_summary"]
        }
        
        return PDFUploadResponse(
            success=True,
            message="PDF analyzed successfully",
            session_id=session_id,
            extracted_text=extracted_text[:500] + "..." if len(extracted_text) > 500 else extracted_text,
            profile_summary=analysis_result["profile_summary"]
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error processing PDF upload: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Error processing PDF: {str(e)}"
        )

@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """Main conversational endpoint"""
    try:
        # Check OpenAI API key
        if not os.getenv("OPENAI_API_KEY"):
            raise HTTPException(
                status_code=500,
                detail="OpenAI API key not configured. Please set OPENAI_API_KEY environment variable."
            )
        
        # Get or create session
        session_id = get_or_create_session(request.session_id)
        context = global_conversation_context
        
        # Generate conversational response
        response_message = generate_conversational_response(request.message, context)
        
        # Generate suggestions
        suggestions = generate_suggestions(context)
        
        # Update conversation context
        update_conversation_context(session_id, request.message, response_message)
        
        return ChatResponse(
            success=True,
            message=response_message,
            session_id=session_id,
            suggestions=suggestions
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Unexpected error in chat: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Internal server error: {str(e)}"
        )

@app.get("/sessions/{session_id}")
async def get_session(session_id: str):
    """Get conversation session details"""
    if session_id not in conversation_sessions:
        raise HTTPException(status_code=404, detail="Session not found")
    
    return conversation_sessions[session_id]

@app.delete("/sessions/{session_id}")
async def delete_session(session_id: str):
    """Delete a conversation session"""
    if session_id in conversation_sessions:
        del conversation_sessions[session_id]
        return {"message": "Session deleted successfully"}
    else:
        raise HTTPException(status_code=404, detail="Session not found")

@app.post("/sessions/{session_id}/job-description")
async def set_job_description(session_id: str, request: JobDescriptionRequest):
    """Set job description for the global session"""
    global_conversation_context.current_job_description = request.job_description
    global_conversation_context.updated_at = datetime.now()
    
    logger.info(f"Job description updated: {request.job_description[:100]}...")
    
    return {"message": "Job description updated successfully"}




if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)

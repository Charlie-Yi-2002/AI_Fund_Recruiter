import streamlit as st
import requests
import json
from typing import Dict, Any
import os
from dotenv import load_dotenv
import uuid
import io

# Load environment variables
load_dotenv()

# Configure Streamlit page
st.set_page_config(
    page_title="VC Recruiter Outreach Assistant",
    page_icon="💼",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for better styling
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 2rem;
    }
    .sub-header {
        font-size: 1.2rem;
        color: #666;
        text-align: center;
        margin-bottom: 2rem;
    }
    .stTextArea > div > div > textarea {
        height: 200px;
    }
    .success-message {
        background-color: #d4edda;
        border: 1px solid #c3e6cb;
        color: #155724;
        padding: 1rem;
        border-radius: 0.375rem;
        margin: 1rem 0;
    }
    .error-message {
        background-color: #f8d7da;
        border: 1px solid #f5c6cb;
        color: #721c24;
        padding: 1rem;
        border-radius: 0.375rem;
        margin: 1rem 0;
    }
</style>
""", unsafe_allow_html=True)

def call_chat_api(message: str, session_id: str = None) -> Dict[str, Any]:
    """Call the conversational backend API"""
    try:
        api_url = "http://localhost:8000/chat"
        
        payload = {
            "message": message,
            "session_id": session_id
        }
        
        response = requests.post(api_url, json=payload, timeout=120)
        response.raise_for_status()
        
        return response.json()
        
    except requests.exceptions.RequestException as e:
        return {
            "success": False,
            "error": f"Error calling API: {str(e)}"
        }
    except Exception as e:
        return {
            "success": False,
            "error": f"Unexpected error: {str(e)}"
        }

def upload_pdf(file, session_id: str = None, job_description: str = None) -> Dict[str, Any]:
    """Upload PDF file to backend for analysis"""
    try:
        api_url = "http://localhost:8000/upload-pdf"
        
        # Prepare the file and form data
        files = {"file": (file.name, file, "application/pdf")}
        data = {}
        
        if session_id:
            data["session_id"] = session_id
        if job_description:
            data["job_description"] = job_description
        
        response = requests.post(api_url, files=files, data=data, timeout=120)
        response.raise_for_status()
        
        return response.json()
        
    except requests.exceptions.RequestException as e:
        return {
            "success": False,
            "error": f"Error uploading PDF: {str(e)}"
        }
    except Exception as e:
        return {
            "success": False,
            "error": f"Unexpected error: {str(e)}"
        }

def set_job_description(session_id: str, job_description: str) -> bool:
    try:
        api_url = f"http://localhost:8000/sessions/{session_id}/job-description"
        
        payload = {
            "job_description": job_description
        }
        
        response = requests.post(api_url, json=payload, timeout=30)
        response.raise_for_status()
        
        return True
        
    except Exception as e:
        st.error(f"Error setting job description: {str(e)}")
        return False


def main():
    # Initialize session state
    if "session_id" not in st.session_state:
        st.session_state.session_id = "global_session"
    if "messages" not in st.session_state:
        st.session_state.messages = []
    if "job_description" not in st.session_state:
        st.session_state.job_description = ""
    
    # Header
    st.markdown('<h1 class="main-header">💼 VC Recruiter Outreach Assistant</h1>', unsafe_allow_html=True)
    st.markdown('<p class="sub-header">Your AI assistant for drafting personalized outreach messages to potential hires</p>', unsafe_allow_html=True)
    
    # Sidebar for job description and session management
    with st.sidebar:
        # Job Description Management
        st.header("📝 Job Description")
        job_description = st.text_area(
            "Current Job Description:",
            value=st.session_state.job_description,
            placeholder="Paste job description here to set context...",
            height=150,
            help="Set this to provide context for outreach message generation"
        )
        
        if st.button("💾 Save Job Description"):
            if job_description.strip():
                st.session_state.job_description = job_description.strip()
                
                # Create a session if one doesn't exist
                if not st.session_state.session_id:
                    # Generate a new session by calling the chat API with a simple message
                    with st.spinner("Creating session..."):
                        response = call_chat_api("Hello", None)
                        if response.get("success"):
                            st.session_state.session_id = response.get("session_id")
                
                # Now save the job description to the session
                if st.session_state.session_id:
                    set_job_description(st.session_state.session_id, job_description.strip())
                    st.success("Job description saved!")
                else:
                    st.error("Failed to create session")
            else:
                st.warning("Please enter a job description")
        
        st.markdown("---")
        
        # PDF Upload Section
        st.header("📄 LinkedIn Profile PDF")
        uploaded_file = st.file_uploader(
            "Upload LinkedIn Profile PDF:",
            type=['pdf'],
            help="Upload a PDF of someone's LinkedIn profile to generate a personalized outreach message"
        )
        
        if uploaded_file is not None:
            if st.button("📤 Analyze PDF"):
                with st.spinner("Analyzing LinkedIn profile PDF..."):
                    # Upload and analyze PDF
                    result = upload_pdf(
                        uploaded_file, 
                        st.session_state.session_id,
                        st.session_state.job_description if st.session_state.job_description else None
                    )
                    
                    if result.get("success"):
                        st.success("PDF analyzed successfully!")
                        
                        # Display results
                        if result.get("profile_summary"):
                            with st.expander("📋 Profile Summary"):
                                st.text(result["profile_summary"])
                        
                        # Add the analysis to chat history
                        st.session_state.messages.append({
                            "role": "assistant",
                            "content": f"I've analyzed the LinkedIn profile PDF and extracted the profile information. You can now ask me to generate a personalized outreach message using this profile data.",
                            "id": str(uuid.uuid4())
                        })
                        st.rerun()
                    else:
                        st.error(f"Error analyzing PDF: {result.get('error', 'Unknown error')}")
        
        st.markdown("---")
        
        # Session Management
        st.header("🔄 Session")
        if st.session_state.session_id:
            st.success(f"Session: {st.session_state.session_id[:8]}...")
            if st.button("🗑️ Clear Session"):
                st.session_state.session_id = None
                st.session_state.messages = []
                st.session_state.job_description = ""
                st.rerun()
        else:
            st.info("No active session")
        
        st.markdown("---")
    
    # Main chat interface
    st.header("💬 Chat")
    
    # Display chat messages
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
            
            # Show suggestions if available
            if message["role"] == "assistant" and "suggestions" in message:
                st.markdown("**Suggestions:**")
                for i, suggestion in enumerate(message["suggestions"]):
                    # Create unique key using message ID and suggestion index
                    message_id = message.get("id", f"msg_{hash(str(message))}")
                    unique_key = f"suggestion_{message_id}_{i}"
                    if st.button(suggestion, key=unique_key):
                        # Add user message
                        st.session_state.messages.append({
                            "role": "user", 
                            "content": suggestion,
                            "id": str(uuid.uuid4())
                        })
                        
                        # Generate response for the suggestion
                        with st.spinner("Generating response..."):
                            response = call_chat_api(suggestion, st.session_state.session_id)
                        
                        if response.get("success"):
                            # Update session ID
                            st.session_state.session_id = response.get("session_id")
                            
                            # Store response with additional data
                            assistant_message = {
                                "role": "assistant",
                                "content": response.get("message", ""),
                                "id": str(uuid.uuid4())
                            }
                            
                            if response.get("suggestions"):
                                assistant_message["suggestions"] = response.get("suggestions")
                            
                            st.session_state.messages.append(assistant_message)
                        else:
                            # Add error message to chat
                            st.session_state.messages.append({
                                "role": "assistant", 
                                "content": f"Error: {response.get('error', 'Unknown error occurred')}",
                                "id": str(uuid.uuid4())
                            })
                        
                        st.rerun()
    
    # Chat input
    if prompt := st.chat_input("Type your message here..."):
        # Check if API key is configured in environment
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            st.error("Please configure your OpenAI API key in the .env file")
            return
        
        # Add user message to chat history
        st.session_state.messages.append({
            "role": "user", 
            "content": prompt,
            "id": str(uuid.uuid4())
        })
        
        # Generate response
        with st.spinner("Generating response..."):
            response = call_chat_api(prompt, st.session_state.session_id)
        
        if response.get("success"):
            # Store response with additional data
            assistant_message = {
                "role": "assistant",
                "content": response.get("message", ""),
                "id": str(uuid.uuid4())
            }
            
            if response.get("suggestions"):
                assistant_message["suggestions"] = response.get("suggestions")
            
            st.session_state.messages.append(assistant_message)
            
            # Rerun to display the new messages
            st.rerun()
        
        else:
            # Add error message to chat
            st.session_state.messages.append({
                "role": "assistant", 
                "content": f"Error: {response.get('error', 'Unknown error occurred')}",
                "id": str(uuid.uuid4())
            })
            st.rerun()
    
    # Footer
    st.markdown("---")
    st.markdown(
        """
        <div style='text-align: center; color: #666; margin-top: 2rem;'>
            <p>💡 <strong>Try these examples:</strong></p>
            <ul style='text-align: left; display: inline-block;'>
                <li>"Help me draft an outreach message using the proven approach"</li>
                <li>"Create a template for cold outreach"</li>
                <li>"What questions should I ask a Python developer?"</li>
                <li>"How do I follow up with a candidate?"</li>
            </ul>
        </div>
        """,
        unsafe_allow_html=True
    )

if __name__ == "__main__":
    main()

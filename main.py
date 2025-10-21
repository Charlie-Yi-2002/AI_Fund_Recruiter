#!/usr/bin/env python3
"""
VC Recruiter Chatbot - Main Application Entry Point

This script provides a simple way to run the VC Recruiter Chatbot application.
It can start either the backend API server or the Streamlit frontend.
"""

import argparse
import subprocess
import sys
import os
import threading
import time
from pathlib import Path

def start_backend():
    """Start the backend API server"""
    print("🚀 Starting backend API server...")
    backend_path = Path(__file__).parent / "backend" / "api.py"
    
    try:
        subprocess.run([
            sys.executable, "-m", "uvicorn", 
            "api:app", 
            "--host", "0.0.0.0", 
            "--port", "8000", 
            "--reload"
        ], cwd=backend_path.parent)
    except KeyboardInterrupt:
        print("\n🛑 Backend server stopped")

def start_frontend():
    """Start the Streamlit frontend"""
    print("🚀 Starting Streamlit frontend...")
    frontend_path = Path(__file__).parent / "frontend" / "app.py"
    
    try:
        subprocess.run([
            sys.executable, "-m", "streamlit", "run", "app.py",
            "--server.port", "8501",
            "--server.address", "0.0.0.0"
        ], cwd=frontend_path.parent)
    except KeyboardInterrupt:
        print("\n🛑 Frontend server stopped")

def start_both():
    """Start both backend and frontend servers"""
    print("🚀 Starting both backend and frontend servers...")
    
    # Start backend in a separate thread
    backend_thread = threading.Thread(target=start_backend)
    backend_thread.daemon = True
    backend_thread.start()
    
    # Wait a moment for backend to start
    time.sleep(2)
    
    # Start frontend
    start_frontend()

def main():
    parser = argparse.ArgumentParser(
        description="VC Recruiter Chatbot - Generate personalized outreach messages"
    )
    
    parser.add_argument(
        "mode",
        choices=["backend", "frontend", "both"],
        help="Choose which component to start"
    )
    
    args = parser.parse_args()
    
    # Check if .env file exists
    env_file = Path(__file__).parent / ".env"
    if not env_file.exists():
        print("⚠️  Warning: .env file not found!")
        print("Please copy env.example to .env and configure your OpenAI API key")
        print("Example: cp env.example .env")
        
        response = input("Continue anyway? (y/N): ")
        if response.lower() != 'y':
            sys.exit(1)
    
    # Start the appropriate component
    if args.mode == "backend":
        start_backend()
    elif args.mode == "frontend":
        start_frontend()
    elif args.mode == "both":
        start_both()

if __name__ == "__main__":
    main()

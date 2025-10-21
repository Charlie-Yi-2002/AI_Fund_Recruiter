# VC Recruiter Chatbot

A powerful chatbot application designed to help VC recruiters generate personalized outreach messages for potential hires sourced from LinkedIn.

## 🚀 Features

- **LinkedIn Profile Analysis**: Automatically extracts key information from LinkedIn profiles
- **AI-Powered Message Generation**: Uses OpenAI's GPT models to create personalized outreach messages
- **Streamlit Frontend**: Beautiful, user-friendly web interface
- **FastAPI Backend**: Robust API for profile scraping and message generation
- **Customizable Templates**: Adjustable message tone and length
- **Profile Summaries**: Quick overview of candidate backgrounds

## 📋 Requirements

- Python 3.8+
- OpenAI API key
- Internet connection for LinkedIn profile scraping

## 🛠️ Installation

1. **Clone or download the project**
   ```bash
   cd AI_Fund
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure environment variables**
   ```bash
   cp env.example .env
   ```
   
   Edit `.env` file and add your OpenAI API key:
   ```
   OPENAI_API_KEY=your_openai_api_key_here
   ```

## 🚀 Usage

### Option 1: Start Both Frontend and Backend
```bash
python main.py both
```

### Option 2: Start Components Separately

**Start Backend API:**
```bash
python main.py backend
```

**Start Frontend (in another terminal):**
```bash
python main.py frontend
```

### Option 3: Manual Start

**Backend:**
```bash
cd backend
uvicorn api:app --host 0.0.0.0 --port 8000 --reload
```

**Frontend:**
```bash
cd frontend
streamlit run app.py --server.port 8501
```

## 🌐 Access the Application

- **Frontend**: http://localhost:8501
- **Backend API**: http://localhost:8000
- **API Documentation**: http://localhost:8000/docs

## 📖 How to Use

1. **Open the Streamlit app** in your browser
2. **Configure your OpenAI API key** in the sidebar
3. **Enter a job description** in the left panel
4. **Paste a LinkedIn profile URL** in the right panel
5. **Click "Generate Personalized Message"**
6. **Review and customize** the generated message
7. **Copy and send** to your candidate

## 🔧 Configuration

### Environment Variables

| Variable | Description | Required |
|----------|-------------|----------|
| `OPENAI_API_KEY` | Your OpenAI API key | Yes |
| `API_HOST` | Backend API host | No (default: localhost) |
| `API_PORT` | Backend API port | No (default: 8000) |
| `STREAMLIT_PORT` | Frontend port | No (default: 8501) |

### Customization Options

- **Response Creativity**: Adjust the temperature slider (0.0-1.0)
- **Message Length**: Set maximum message length (100-500 characters)
- **Rate Limiting**: Configure requests per minute

## 🏗️ Project Structure

```
AI_Fund/
├── backend/
│   └── api.py              # FastAPI backend server
├── frontend/
│   └── app.py              # Streamlit frontend application
├── requirements.txt        # Python dependencies
├── env.example            # Environment variables template
├── main.py                # Application entry point
└── README.md              # This file
```

## 🔒 Security Notes

- **API Key Protection**: Never commit your `.env` file to version control
- **Rate Limiting**: LinkedIn may rate limit requests; use responsibly
- **Data Privacy**: Profile data is processed temporarily and not stored

## 🐛 Troubleshooting

### Common Issues

1. **"OpenAI API key not configured"**
   - Make sure you've created a `.env` file with your API key
   - Verify the API key is valid and has sufficient credits

2. **"Invalid LinkedIn URL"**
   - Ensure the URL contains `linkedin.com/in/`
   - Check that the profile is public

3. **"Error extracting profile data"**
   - LinkedIn profiles may be private or require login
   - Try with a different public profile

4. **Import errors**
   - Run `pip install -r requirements.txt`
   - Check Python version (3.8+ required)

### Debug Mode

Enable debug logging by setting:
```
LOG_LEVEL=DEBUG
```

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License.

## 🆘 Support

For issues and questions:
1. Check the troubleshooting section
2. Review the API documentation at `/docs`
3. Open an issue with detailed error information

## 🔮 Future Enhancements

- [ ] LinkedIn API integration for better data extraction
- [ ] Email integration for direct sending
- [ ] Template management system
- [ ] Analytics and tracking
- [ ] Multi-language support
- [ ] Batch processing capabilities

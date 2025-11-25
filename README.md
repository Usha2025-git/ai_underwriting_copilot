# 🏦 AI Underwriting Copilot

An AI-powered loan underwriting assistant that automates risk assessment for loan applications. Built with Claude AI, LangChain, FastAPI, and Streamlit.

![Python](https://img.shields.io/badge/Python-3.9+-blue)
![Claude](https://img.shields.io/badge/AI-Claude%20API-orange)
![FastAPI](https://img.shields.io/badge/Backend-FastAPI-green)
![Streamlit](https://img.shields.io/badge/Frontend-Streamlit-red)

## 🌟 Features

- **📤 PDF Upload**: Upload loan application PDFs and automatically extract applicant data
- **🤖 AI Risk Analysis**: Claude AI analyzes risk factors and provides recommendations
- **📋 Policy Compliance**: RAG system checks applications against underwriting policies
- **💬 Chat Interface**: Ask questions about applications or underwriting criteria
- **📊 Analytics Dashboard**: Visualize application metrics and trends

## 🚀 Quick Start

### Prerequisites
- Python 3.9+
- Claude API Key ([Get one here](https://console.anthropic.com/))

### Installation

```bash
# Clone the repository
git clone https://github.com/YOUR_USERNAME/ai-underwriting-copilot.git
cd ai-underwriting-copilot

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Set up environment variables
cp .env.example .env
# Edit .env and add your ANTHROPIC_API_KEY
```

### Running the Application

**Terminal 1 - Start API:**
```bash
uvicorn src.api:app --reload
```

**Terminal 2 - Start UI:**
```bash
streamlit run src/app.py
```

Open http://localhost:8501 in your browser!

## 📁 Project Structure

```
ai_underwriting_copilot/
├── data/
│   └── loan_applications.csv     # Sample loan data
├── policies/
│   └── underwriting_guidelines.txt  # Policy documents
├── src/
│   ├── data_loader.py            # Data management
│   ├── pdf_parser.py             # PDF extraction with AI
│   ├── risk_analyzer.py          # AI risk assessment
│   ├── rag_system.py             # Policy RAG system
│   ├── underwriting_agent.py     # Main orchestrator
│   ├── api.py                    # FastAPI backend
│   └── app.py                    # Streamlit UI
├── .env.example                  # Environment template
├── requirements.txt              # Dependencies
└── README.md
```

## 🔌 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/health` | Health check |
| GET | `/applications` | List all applications |
| GET | `/applications/{id}` | Get single application |
| POST | `/upload-pdf` | Upload PDF & extract data |
| POST | `/analyze` | Analyze application by ID |
| POST | `/analyze-pdf` | Upload PDF & full analysis |
| POST | `/chat` | Chat with AI assistant |
| GET | `/metrics` | Dashboard metrics |

## 🎯 How It Works

1. **PDF Upload**: User uploads a loan application PDF
2. **Data Extraction**: `pdfplumber` extracts text, Claude AI parses into structured data
3. **Risk Analysis**: AI evaluates credit score, DTI, employment, etc.
4. **Policy Check**: RAG system retrieves relevant underwriting policies
5. **Decision**: AI provides Approve/Review/Decline with confidence score

## 🛠️ Technology Stack

- **LLM**: Claude API (Anthropic)
- **Framework**: LangChain
- **Vector DB**: ChromaDB
- **Backend**: FastAPI
- **Frontend**: Streamlit
- **PDF Processing**: pdfplumber

## 📈 Demo

Upload a loan application PDF and watch the AI:
- Extract applicant information automatically
- Analyze risk factors in seconds
- Check compliance with underwriting policies
- Provide a recommendation with rationale

## 🚢 Deployment

### Deploy to Render

1. Push code to GitHub
2. Create new Web Service on [Render](https://render.com)
3. Connect your GitHub repo
4. Set environment variables:
   - `ANTHROPIC_API_KEY`
5. Deploy!

## 📝 License

MIT License - feel free to use for your own projects!

## 👤 Author

Built for Avant AI Product Manager role demonstration.

---

**Questions?** Open an issue or reach out!

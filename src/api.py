"""
FastAPI Backend for AI Underwriting Copilot
Provides REST API endpoints for the underwriting system
"""

import os
import sys
from typing import Optional
from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv

# Add src directory to path
sys.path.append(os.path.dirname(__file__))

from data_loader import (
    get_application_by_id, 
    get_all_applications, 
    get_pending_applications,
    update_application_status,
    get_metrics
)
from pdf_parser import parse_pdf_bytes
from risk_analyzer import analyze_risk
from underwriting_agent import get_copilot

load_dotenv()

# Initialize FastAPI app
app = FastAPI(
    title="AI Underwriting Copilot API",
    description="AI-powered loan underwriting assistant for Avant",
    version="1.0.0"
)

# CORS middleware for Streamlit frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Request/Response Models
class AnalyzeRequest(BaseModel):
    application_id: str

class ChatRequest(BaseModel):
    question: str
    application_id: Optional[str] = None

class StatusUpdateRequest(BaseModel):
    status: str

class AnalyzeResponse(BaseModel):
    success: bool
    application_id: str
    applicant_name: Optional[str]
    risk_analysis: dict
    policy_compliance: dict
    final_decision: str
    confidence: int
    rationale: str
    next_steps: list

# ============================================================
# ENDPOINT 1: Health Check
# ============================================================
@app.get("/health")
def health_check():
    """
    Health check endpoint
    
    Returns:
        dict: Status and version info
    """
    return {
        "status": "healthy",
        "version": "1.0.0",
        "service": "AI Underwriting Copilot"
    }

# ============================================================
# ENDPOINT 2: List All Applications
# ============================================================
@app.get("/applications")
def list_applications():
    """
    Get all loan applications
    
    Returns:
        list: All applications
    """
    applications = get_all_applications()
    return {
        "count": len(applications),
        "applications": applications
    }

# ============================================================
# ENDPOINT 3: Get Single Application
# ============================================================
@app.get("/applications/{application_id}")
def get_application(application_id: str):
    """
    Get a specific application by ID
    
    Args:
        application_id: Application ID (e.g., 'LA001')
    
    Returns:
        dict: Application data
    """
    app = get_application_by_id(application_id)
    
    if not app:
        raise HTTPException(status_code=404, detail=f"Application {application_id} not found")
    
    return app

# ============================================================
# ENDPOINT 4: Upload PDF & Extract Data
# ============================================================
@app.post("/upload-pdf")
async def upload_pdf(file: UploadFile = File(...)):
    """
    Upload a PDF loan application and extract data
    
    Args:
        file: PDF file upload
    
    Returns:
        dict: Extracted application data
    """
    if not file.filename.endswith('.pdf'):
        raise HTTPException(status_code=400, detail="Only PDF files are accepted")
    
    # Read PDF content
    pdf_bytes = await file.read()
    
    # Parse PDF
    result = parse_pdf_bytes(pdf_bytes, file.filename)
    
    if not result['success']:
        raise HTTPException(status_code=400, detail=result['error'])
    
    return {
        "success": True,
        "filename": file.filename,
        "extracted_data": result['data']
    }

# ============================================================
# ENDPOINT 5: Analyze Application by ID
# ============================================================
@app.post("/analyze")
def analyze_application(request: AnalyzeRequest):
    """
    Analyze an existing loan application
    
    Args:
        request: Contains application_id
    
    Returns:
        dict: Complete risk analysis and decision
    """
    copilot = get_copilot()
    result = copilot.process_application(request.application_id)
    
    if not result['success']:
        raise HTTPException(status_code=404, detail=result['error'])
    
    return result

# ============================================================
# ENDPOINT 6: Upload PDF & Full Analysis (Main Feature!)
# ============================================================
@app.post("/analyze-pdf")
async def analyze_pdf(file: UploadFile = File(...)):
    """
    Upload PDF and perform complete underwriting analysis
    
    This is the main feature - upload a loan application PDF and get:
    - Extracted applicant data
    - Risk analysis
    - Policy compliance check
    - Final decision with rationale
    
    Args:
        file: PDF file upload
    
    Returns:
        dict: Complete analysis results
    """
    if not file.filename.endswith('.pdf'):
        raise HTTPException(status_code=400, detail="Only PDF files are accepted")
    
    # Read PDF content
    pdf_bytes = await file.read()
    
    # Process with copilot
    copilot = get_copilot()
    result = copilot.process_pdf_bytes(pdf_bytes, file.filename)
    
    if not result['success']:
        raise HTTPException(
            status_code=400, 
            detail=f"Analysis failed at {result.get('stage', 'unknown')}: {result.get('error')}"
        )
    
    return result

# ============================================================
# ENDPOINT 7: Chat with Copilot
# ============================================================
@app.post("/chat")
def chat_with_copilot(request: ChatRequest):
    """
    Chat with the AI underwriting copilot
    
    Args:
        request: Contains question and optional application_id
    
    Returns:
        dict: AI response
    """
    copilot = get_copilot()
    response = copilot.chat(request.question, request.application_id)
    
    return {
        "question": request.question,
        "application_id": request.application_id,
        "response": response
    }

# ============================================================
# ENDPOINT 8: Update Application Status
# ============================================================
@app.put("/applications/{application_id}/status")
def update_status(application_id: str, request: StatusUpdateRequest):
    """
    Update the status of an application
    
    Args:
        application_id: Application ID
        request: Contains new status
    
    Returns:
        dict: Update confirmation
    """
    valid_statuses = ['pending', 'approved', 'declined', 'review']
    
    if request.status not in valid_statuses:
        raise HTTPException(
            status_code=400, 
            detail=f"Invalid status. Must be one of: {valid_statuses}"
        )
    
    success = update_application_status(application_id, request.status)
    
    if not success:
        raise HTTPException(status_code=404, detail=f"Application {application_id} not found")
    
    return {
        "success": True,
        "application_id": application_id,
        "new_status": request.status
    }

# ============================================================
# ENDPOINT 9: Get Dashboard Metrics
# ============================================================
@app.get("/metrics")
def get_dashboard_metrics():
    """
    Get summary metrics for dashboard
    
    Returns:
        dict: Metrics including counts, averages
    """
    return get_metrics()


# Run with: uvicorn api:app --reload
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

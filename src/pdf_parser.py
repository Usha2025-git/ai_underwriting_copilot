"""
PDF Parser Module for AI Underwriting Copilot
Extracts loan application data from uploaded PDF documents using AI
"""

import os
import json
import pdfplumber
from anthropic import Anthropic
from dotenv import load_dotenv

load_dotenv()

# Initialize Anthropic client
client = Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))


def extract_text_from_pdf(pdf_path):
    """
    Extract raw text from a PDF file
    
    Args:
        pdf_path (str): Path to the PDF file
    
    Returns:
        str: Extracted text content
    """
    text = ""
    try:
        with pdfplumber.open(pdf_path) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    text += page_text + "\n"
    except Exception as e:
        print(f"Error extracting PDF text: {e}")
        return None
    
    return text


def parse_loan_application_with_ai(text):
    """
    Use Claude AI to intelligently parse loan application text into structured data
    
    Args:
        text (str): Raw text extracted from PDF
    
    Returns:
        dict: Structured loan application data
    """
    prompt = f"""You are an expert at extracting structured data from loan application documents.

Extract the following information from this loan application text and return ONLY a valid JSON object.
If a field is not found, use null.

Required fields:
- applicant_name: Full name of the applicant
- credit_score: Credit score (integer)
- income: Annual income (integer, no commas or $)
- loan_amount: Requested loan amount (integer, no commas or $)
- employment_status: One of "Employed", "Self-Employed", "Unemployed", "Retired"
- employer: Name of employer (if applicable)
- years_employed: Years at current job (integer)
- debt_to_income: DTI ratio as decimal (e.g., 0.28 for 28%)
- loan_purpose: Purpose of the loan
- loan_term: Loan term (e.g., "30 years")
- email: Email address
- phone: Phone number
- date_of_birth: Date of birth
- monthly_debt: Monthly debt payments (integer)

LOAN APPLICATION TEXT:
{text}

Return ONLY the JSON object, no other text or explanation. Example format:
{{"applicant_name": "John Doe", "credit_score": 720, "income": 75000, ...}}
"""

    try:
        response = client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=1000,
            messages=[
                {"role": "user", "content": prompt}
            ]
        )
        
        # Extract JSON from response
        response_text = response.content[0].text.strip()
        
        # Clean up response if it has markdown code blocks
        if response_text.startswith("```"):
            response_text = response_text.split("```")[1]
            if response_text.startswith("json"):
                response_text = response_text[4:]
        response_text = response_text.strip()
        
        # Parse JSON
        data = json.loads(response_text)
        
        # Add extraction metadata
        data['extraction_confidence'] = 0.95
        data['extraction_method'] = 'ai_parsing'
        
        return data
        
    except json.JSONDecodeError as e:
        print(f"JSON parsing error: {e}")
        return None
    except Exception as e:
        print(f"AI parsing error: {e}")
        return None


def parse_loan_pdf(pdf_path):
    """
    Main function to parse a loan application PDF
    
    Args:
        pdf_path (str): Path to the PDF file
    
    Returns:
        dict: Structured loan application data with status
    """
    # Step 1: Extract text from PDF
    print(f"Extracting text from: {pdf_path}")
    text = extract_text_from_pdf(pdf_path)
    
    if not text:
        return {
            "success": False,
            "error": "Could not extract text from PDF",
            "data": None
        }
    
    print(f"Extracted {len(text)} characters")
    
    # Step 2: Parse with AI
    print("Parsing with Claude AI...")
    data = parse_loan_application_with_ai(text)
    
    if not data:
        return {
            "success": False,
            "error": "Could not parse loan application data",
            "data": None
        }
    
    # Step 3: Validate required fields
    required_fields = ['applicant_name', 'credit_score', 'income', 'loan_amount']
    missing_fields = [f for f in required_fields if not data.get(f)]
    
    if missing_fields:
        return {
            "success": False,
            "error": f"Missing required fields: {missing_fields}",
            "data": data
        }
    
    return {
        "success": True,
        "error": None,
        "data": data
    }


def parse_pdf_bytes(pdf_bytes, filename="uploaded.pdf"):
    """
    Parse PDF from bytes (for API file uploads)
    
    Args:
        pdf_bytes (bytes): PDF file content
        filename (str): Original filename
    
    Returns:
        dict: Parsed loan application data
    """
    import tempfile
    
    # Save bytes to temporary file
    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
        tmp.write(pdf_bytes)
        tmp_path = tmp.name
    
    try:
        result = parse_loan_pdf(tmp_path)
    finally:
        # Clean up temp file
        os.unlink(tmp_path)
    
    return result


# Test the module
if __name__ == "__main__":
    print("=" * 50)
    print("Testing PDF Parser Module")
    print("=" * 50)
    
    # Test with sample text (simulating PDF extraction)
    sample_text = """
    LOAN APPLICATION FORM
    
    Application ID: LA006
    Date: 2024-01-15
    
    APPLICANT INFORMATION
    Full Name: Michael Johnson
    Date of Birth: 1985-03-22
    Email: michael.j@email.com
    Phone: (555) 123-4567
    
    FINANCIAL INFORMATION
    Annual Income: $85,000
    Employment Status: Employed
    Employer: Tech Corp Inc.
    Years Employed: 5
    Credit Score: 710
    
    LOAN DETAILS
    Loan Amount Requested: $275,000
    Loan Purpose: Home Purchase
    Loan Term: 30 years
    
    DEBT INFORMATION
    Monthly Debt Payments: $1,500
    Debt-to-Income Ratio: 28%
    """
    
    print("\nTesting AI parsing with sample text...")
    result = parse_loan_application_with_ai(sample_text)
    
    if result:
        print("\n✓ Successfully parsed loan application:")
        print(json.dumps(result, indent=2))
    else:
        print("\n✗ Failed to parse loan application")
    
    print("\n" + "=" * 50)
    print("Test complete!")
    print("=" * 50)

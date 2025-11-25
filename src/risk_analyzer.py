"""
Risk Analyzer Agent for AI Underwriting Copilot
Uses Claude AI to analyze loan application risk
"""

import os
import json
from anthropic import Anthropic
from dotenv import load_dotenv

load_dotenv()

# Initialize Anthropic client
client = Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))


def analyze_risk(application_data):
    """
    AI agent that analyzes loan application risk
    
    Args:
        application_data (dict): Loan application data
    
    Returns:
        dict: Risk analysis results
    """
    prompt = f"""You are an expert loan underwriting AI assistant for a fintech company.

Analyze this loan application and provide a comprehensive risk assessment.

APPLICATION DETAILS:
- Applicant Name: {application_data.get('applicant_name', 'N/A')}
- Credit Score: {application_data.get('credit_score', 'N/A')}
- Annual Income: ${application_data.get('income', 'N/A')}
- Loan Amount Requested: ${application_data.get('loan_amount', 'N/A')}
- Employment Status: {application_data.get('employment_status', 'N/A')}
- Debt-to-Income Ratio: {application_data.get('debt_to_income', 'N/A')}
- Loan Purpose: {application_data.get('loan_purpose', 'N/A')}
- Years Employed: {application_data.get('years_employed', 'N/A')}

UNDERWRITING CRITERIA:
- Credit Score: 750+ Excellent, 700-749 Good, 650-699 Fair, 600-649 Poor, <600 Very Poor
- DTI Ratio: <28% Excellent, 28-36% Acceptable, 36-43% Elevated, >43% High Risk
- Employment: 2+ years preferred, Self-employed needs extra documentation

Provide your analysis as a JSON object with this EXACT structure:
{{
    "risk_level": "Low|Medium|High",
    "risk_score": <number 0-100, where 0 is lowest risk>,
    "recommendation": "Approve|Review|Decline",
    "confidence": <number 0-100>,
    "key_factors": [
        "Factor 1 description",
        "Factor 2 description",
        "Factor 3 description"
    ],
    "concerns": [
        "Concern 1 if any",
        "Concern 2 if any"
    ],
    "suggested_terms": {{
        "interest_rate": "X.XX%",
        "loan_term": "XX years",
        "down_payment": "XX%",
        "conditions": ["condition 1", "condition 2"]
    }},
    "rationale": "2-3 sentence explanation of the decision"
}}

Return ONLY the JSON object, no other text.
"""

    try:
        response = client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=1500,
            messages=[
                {"role": "user", "content": prompt}
            ]
        )
        
        response_text = response.content[0].text.strip()
        
        # Clean up markdown if present
        if response_text.startswith("```"):
            response_text = response_text.split("```")[1]
            if response_text.startswith("json"):
                response_text = response_text[4:]
        response_text = response_text.strip()
        
        analysis = json.loads(response_text)
        return analysis
        
    except json.JSONDecodeError as e:
        print(f"JSON parsing error: {e}")
        return get_fallback_analysis(application_data)
    except Exception as e:
        print(f"Risk analysis error: {e}")
        return get_fallback_analysis(application_data)


def get_fallback_analysis(application_data):
    """
    Provide rule-based fallback analysis if AI fails
    """
    credit_score = application_data.get('credit_score', 0)
    dti = application_data.get('debt_to_income', 1)
    employment = application_data.get('employment_status', 'Unknown')
    
    # Simple rule-based scoring
    risk_score = 50
    
    # Credit score impact
    if credit_score >= 750:
        risk_score -= 20
    elif credit_score >= 700:
        risk_score -= 10
    elif credit_score >= 650:
        risk_score += 10
    elif credit_score >= 600:
        risk_score += 20
    else:
        risk_score += 30
    
    # DTI impact
    if dti < 0.28:
        risk_score -= 15
    elif dti < 0.36:
        risk_score -= 5
    elif dti < 0.43:
        risk_score += 10
    else:
        risk_score += 25
    
    # Employment impact
    if employment == 'Unemployed':
        risk_score += 25
    elif employment == 'Self-Employed':
        risk_score += 5
    
    # Determine recommendation
    if risk_score <= 35:
        recommendation = "Approve"
        risk_level = "Low"
    elif risk_score <= 55:
        recommendation = "Review"
        risk_level = "Medium"
    else:
        recommendation = "Decline"
        risk_level = "High"
    
    return {
        "risk_level": risk_level,
        "risk_score": min(max(risk_score, 0), 100),
        "recommendation": recommendation,
        "confidence": 70,
        "key_factors": [
            f"Credit score: {credit_score}",
            f"DTI ratio: {dti*100:.1f}%",
            f"Employment: {employment}"
        ],
        "concerns": [],
        "suggested_terms": {
            "interest_rate": "7.5%",
            "loan_term": "30 years",
            "down_payment": "10%",
            "conditions": []
        },
        "rationale": "Analysis based on standard underwriting criteria."
    }


def get_quick_assessment(credit_score, dti, loan_amount, income):
    """
    Quick pre-qualification check
    
    Returns:
        dict: Quick assessment result
    """
    loan_to_income = loan_amount / income if income > 0 else 999
    
    issues = []
    if credit_score < 620:
        issues.append("Credit score below minimum threshold")
    if dti > 0.43:
        issues.append("DTI exceeds QM limit")
    if loan_to_income > 5:
        issues.append("Loan amount high relative to income")
    
    if not issues:
        status = "Pre-qualified"
        message = "Application meets basic criteria for review"
    elif len(issues) == 1:
        status = "Conditional"
        message = f"May qualify with conditions: {issues[0]}"
    else:
        status = "Not Pre-qualified"
        message = f"Multiple concerns: {', '.join(issues)}"
    
    return {
        "status": status,
        "message": message,
        "issues": issues
    }


# Test the module
if __name__ == "__main__":
    print("=" * 50)
    print("Testing Risk Analyzer Module")
    print("=" * 50)
    
    # Test application
    test_app = {
        "applicant_name": "John Smith",
        "credit_score": 720,
        "income": 75000,
        "loan_amount": 250000,
        "employment_status": "Employed",
        "debt_to_income": 0.25,
        "loan_purpose": "Home Purchase",
        "years_employed": 5
    }
    
    print("\nAnalyzing test application...")
    print(f"Applicant: {test_app['applicant_name']}")
    print(f"Credit Score: {test_app['credit_score']}")
    print(f"Income: ${test_app['income']}")
    print(f"Loan Amount: ${test_app['loan_amount']}")
    
    result = analyze_risk(test_app)
    
    print("\n✓ Risk Analysis Result:")
    print(json.dumps(result, indent=2))
    
    # Test quick assessment
    print("\n" + "-" * 50)
    print("Testing Quick Assessment...")
    quick = get_quick_assessment(720, 0.25, 250000, 75000)
    print(f"Status: {quick['status']}")
    print(f"Message: {quick['message']}")
    
    print("\n" + "=" * 50)
    print("Test complete!")
    print("=" * 50)

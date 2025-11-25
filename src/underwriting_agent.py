"""
Underwriting Agent for AI Underwriting Copilot
Main orchestrator that combines PDF parsing, risk analysis, and RAG
"""

import os
import json
from anthropic import Anthropic
from dotenv import load_dotenv

from data_loader import get_application_by_id, add_application, update_application_status
from pdf_parser import parse_loan_pdf, parse_pdf_bytes
from risk_analyzer import analyze_risk
from rag_system import get_rag_system, query_policies

load_dotenv()

# Initialize Anthropic client
client = Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))


class UnderwritingCopilot:
    """Main AI Copilot for loan underwriting"""
    
    def __init__(self):
        self.rag = get_rag_system()
    
    def process_pdf(self, pdf_path):
        """
        Full pipeline: Parse PDF → Analyze Risk → Make Decision
        
        Args:
            pdf_path (str): Path to uploaded PDF
        
        Returns:
            dict: Complete analysis results
        """
        # Step 1: Extract data from PDF
        print("Step 1: Extracting data from PDF...")
        extraction_result = parse_loan_pdf(pdf_path)
        
        if not extraction_result['success']:
            return {
                "success": False,
                "error": extraction_result['error'],
                "stage": "pdf_extraction"
            }
        
        extracted_data = extraction_result['data']
        print(f"  ✓ Extracted data for: {extracted_data.get('applicant_name', 'Unknown')}")
        
        # Step 2: Add to database
        print("Step 2: Adding to database...")
        app_id = add_application(extracted_data)
        print(f"  ✓ Created application: {app_id}")
        
        # Step 3: Analyze risk
        print("Step 3: Analyzing risk with AI...")
        risk_analysis = analyze_risk(extracted_data)
        print(f"  ✓ Risk Level: {risk_analysis.get('risk_level', 'Unknown')}")
        
        # Step 4: Check policy compliance
        print("Step 4: Checking policy compliance...")
        policy_compliance = self._check_compliance(extracted_data)
        print(f"  ✓ Compliance checks completed")
        
        # Step 5: Generate final decision
        print("Step 5: Generating final decision...")
        final_decision = self._make_final_decision(
            extracted_data, risk_analysis, policy_compliance
        )
        print(f"  ✓ Decision: {final_decision['decision']}")
        
        # Step 6: Update application status
        status_map = {"Approve": "approved", "Decline": "declined", "Review": "pending"}
        new_status = status_map.get(final_decision['decision'], 'pending')
        update_application_status(app_id, new_status)
        
        return {
            "success": True,
            "application_id": app_id,
            "applicant_name": extracted_data.get('applicant_name'),
            "extracted_data": extracted_data,
            "risk_analysis": risk_analysis,
            "policy_compliance": policy_compliance,
            "final_decision": final_decision['decision'],
            "confidence": final_decision['confidence'],
            "rationale": final_decision['rationale'],
            "next_steps": final_decision['next_steps']
        }
    
    def process_pdf_bytes(self, pdf_bytes, filename="upload.pdf"):
        """Process PDF from bytes (for API uploads)"""
        import tempfile
        
        with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
            tmp.write(pdf_bytes)
            tmp_path = tmp.name
        
        try:
            result = self.process_pdf(tmp_path)
        finally:
            os.unlink(tmp_path)
        
        return result
    
    def process_application(self, app_id):
        """
        Analyze an existing application by ID
        
        Args:
            app_id (str): Application ID
        
        Returns:
            dict: Analysis results
        """
        # Get application data
        app_data = get_application_by_id(app_id)
        
        if not app_data:
            return {
                "success": False,
                "error": f"Application {app_id} not found"
            }
        
        # Analyze risk
        risk_analysis = analyze_risk(app_data)
        
        # Check compliance
        policy_compliance = self._check_compliance(app_data)
        
        # Make decision
        final_decision = self._make_final_decision(
            app_data, risk_analysis, policy_compliance
        )
        
        return {
            "success": True,
            "application_id": app_id,
            "applicant_name": app_data.get('applicant_name'),
            "risk_analysis": risk_analysis,
            "policy_compliance": policy_compliance,
            "final_decision": final_decision['decision'],
            "confidence": final_decision['confidence'],
            "rationale": final_decision['rationale'],
            "next_steps": final_decision['next_steps']
        }
    
    def _check_compliance(self, app_data):
        """Check application against underwriting policies"""
        compliance = {
            "credit_check": {"status": "PASS", "details": ""},
            "dti_check": {"status": "PASS", "details": ""},
            "employment_check": {"status": "PASS", "details": ""},
            "overall": "PASS"
        }
        
        credit_score = app_data.get('credit_score', 0)
        dti = app_data.get('debt_to_income', 1)
        employment = app_data.get('employment_status', 'Unknown')
        
        # Credit score check
        if credit_score >= 700:
            compliance["credit_check"] = {
                "status": "PASS",
                "details": f"Credit score {credit_score} meets Good/Excellent threshold (700+)"
            }
        elif credit_score >= 650:
            compliance["credit_check"] = {
                "status": "WARNING",
                "details": f"Credit score {credit_score} is Fair - manual review required"
            }
        elif credit_score >= 600:
            compliance["credit_check"] = {
                "status": "WARNING",
                "details": f"Credit score {credit_score} is Poor - senior review required"
            }
        else:
            compliance["credit_check"] = {
                "status": "FAIL",
                "details": f"Credit score {credit_score} below minimum threshold (600)"
            }
        
        # DTI check
        if dti < 0.28:
            compliance["dti_check"] = {
                "status": "PASS",
                "details": f"DTI {dti*100:.1f}% is Excellent (under 28%)"
            }
        elif dti < 0.36:
            compliance["dti_check"] = {
                "status": "PASS",
                "details": f"DTI {dti*100:.1f}% is Acceptable (under 36%)"
            }
        elif dti < 0.43:
            compliance["dti_check"] = {
                "status": "WARNING",
                "details": f"DTI {dti*100:.1f}% is Elevated - needs compensating factors"
            }
        else:
            compliance["dti_check"] = {
                "status": "FAIL",
                "details": f"DTI {dti*100:.1f}% exceeds QM limit (43%)"
            }
        
        # Employment check
        if employment == 'Employed':
            compliance["employment_check"] = {
                "status": "PASS",
                "details": "Standard employment - verify with pay stubs"
            }
        elif employment == 'Self-Employed':
            compliance["employment_check"] = {
                "status": "WARNING",
                "details": "Self-employed - requires 2 years tax returns"
            }
        elif employment == 'Retired':
            compliance["employment_check"] = {
                "status": "WARNING",
                "details": "Retired - verify retirement income sources"
            }
        else:
            compliance["employment_check"] = {
                "status": "FAIL",
                "details": f"Employment status '{employment}' - generally decline"
            }
        
        # Overall status
        statuses = [
            compliance["credit_check"]["status"],
            compliance["dti_check"]["status"],
            compliance["employment_check"]["status"]
        ]
        
        if "FAIL" in statuses:
            compliance["overall"] = "FAIL"
        elif "WARNING" in statuses:
            compliance["overall"] = "WARNING"
        else:
            compliance["overall"] = "PASS"
        
        return compliance
    
    def _make_final_decision(self, app_data, risk_analysis, compliance):
        """Make final underwriting decision"""
        risk_level = risk_analysis.get('risk_level', 'High')
        risk_recommendation = risk_analysis.get('recommendation', 'Review')
        compliance_status = compliance.get('overall', 'FAIL')
        
        # Decision logic
        if compliance_status == "FAIL":
            decision = "Decline"
            confidence = 85
            next_steps = [
                "Send decline notification to applicant",
                "Document reasons for decline",
                "Provide credit improvement suggestions"
            ]
        elif compliance_status == "WARNING" or risk_level == "High":
            decision = "Review"
            confidence = 70
            next_steps = [
                "Escalate to senior underwriter",
                "Request additional documentation",
                "Verify compensating factors"
            ]
        elif risk_level == "Low" and compliance_status == "PASS":
            decision = "Approve"
            confidence = 90
            next_steps = [
                "Generate loan offer letter",
                "Schedule closing",
                "Order property appraisal"
            ]
        else:
            decision = "Review"
            confidence = 75
            next_steps = [
                "Additional review recommended",
                "Verify all documentation",
                "Consider compensating factors"
            ]
        
        rationale = f"Based on {risk_level} risk assessment and {compliance_status} compliance check. "
        rationale += risk_analysis.get('rationale', '')
        
        return {
            "decision": decision,
            "confidence": confidence,
            "rationale": rationale,
            "next_steps": next_steps
        }
    
    def chat(self, question, app_id=None):
        """
        Chat interface for underwriters to ask questions
        
        Args:
            question (str): User question
            app_id (str): Optional application ID for context
        
        Returns:
            str: AI response
        """
        # Build context
        context = ""
        
        if app_id:
            app_data = get_application_by_id(app_id)
            if app_data:
                context += f"""
CURRENT APPLICATION CONTEXT:
- Application ID: {app_id}
- Applicant: {app_data.get('applicant_name', 'N/A')}
- Credit Score: {app_data.get('credit_score', 'N/A')}
- Income: ${app_data.get('income', 'N/A')}
- Loan Amount: ${app_data.get('loan_amount', 'N/A')}
- DTI: {app_data.get('debt_to_income', 'N/A')}
- Employment: {app_data.get('employment_status', 'N/A')}
- Status: {app_data.get('status', 'N/A')}

"""
        
        # Get relevant policies
        policy_context = query_policies(question, n_results=2)
        
        prompt = f"""You are an expert underwriting assistant for a fintech company.
Answer the user's question based on the context and policies provided.
Be helpful, accurate, and reference specific policy requirements when relevant.

{context}

RELEVANT UNDERWRITING POLICIES:
{policy_context}

USER QUESTION: {question}

Provide a clear, helpful response:"""

        try:
            response = client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=1000,
                messages=[
                    {"role": "user", "content": prompt}
                ]
            )
            
            return response.content[0].text
            
        except Exception as e:
            return f"I apologize, but I encountered an error: {str(e)}. Please try again."


# Global copilot instance
_copilot = None

def get_copilot():
    """Get or create copilot instance"""
    global _copilot
    if _copilot is None:
        _copilot = UnderwritingCopilot()
    return _copilot


# Test the module
if __name__ == "__main__":
    print("=" * 50)
    print("Testing Underwriting Agent Module")
    print("=" * 50)
    
    copilot = UnderwritingCopilot()
    
    # Test process_application
    print("\nTesting process_application('LA001')...")
    result = copilot.process_application("LA001")
    
    if result['success']:
        print(f"\n✓ Analysis complete for {result['applicant_name']}")
        print(f"  Risk Level: {result['risk_analysis'].get('risk_level')}")
        print(f"  Recommendation: {result['risk_analysis'].get('recommendation')}")
        print(f"  Final Decision: {result['final_decision']}")
        print(f"  Confidence: {result['confidence']}%")
    else:
        print(f"\n✗ Error: {result.get('error')}")
    
    # Test chat
    print("\n" + "-" * 50)
    print("Testing chat functionality...")
    response = copilot.chat("What is the maximum DTI ratio allowed?")
    print(f"\nQuestion: What is the maximum DTI ratio allowed?")
    print(f"Response: {response[:300]}...")
    
    print("\n" + "=" * 50)
    print("Test complete!")
    print("=" * 50)

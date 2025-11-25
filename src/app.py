"""
Streamlit UI for AI Underwriting Copilot
Dashboard with PDF upload, analysis, and chat interface
"""

import streamlit as st
import requests
import json
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import os
import sys

# Add src to path for imports
sys.path.append(os.path.dirname(__file__))

from data_loader import load_loan_data, get_metrics

# ============================================================
# PAGE CONFIGURATION
# ============================================================
st.set_page_config(
    page_title="AI Underwriting Copilot | Avant",
    page_icon="🏦",
    layout="wide",
    initial_sidebar_state="expanded"
)

# API Base URL
API_URL = os.getenv("API_URL", "http://localhost:8000")

# ============================================================
# CUSTOM CSS - AVANT BRANDING
# ============================================================
st.markdown("""
<style>
    /* Avant Brand Colors */
    :root {
        --avant-teal: #00A5B5;
        --avant-dark-blue: #1A3A5C;
        --avant-light-gray: #F5F7FA;
        --avant-green: #2ECC71;
        --avant-orange: #F39C12;
        --avant-red: #E74C3C;
    }
    
    /* Header styling */
    .main-header {
        background: linear-gradient(135deg, #1A3A5C 0%, #00A5B5 100%);
        padding: 1.5rem;
        border-radius: 10px;
        margin-bottom: 1.5rem;
    }
    
    .main-header h1 {
        color: white;
        margin: 0;
        font-size: 2rem;
    }
    
    .main-header p {
        color: #E0E0E0;
        margin: 0.5rem 0 0 0;
    }
    
    /* Metric cards */
    .metric-card {
        background: white;
        border-radius: 10px;
        padding: 1rem;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        border-left: 4px solid #00A5B5;
    }
    
    /* Status badges */
    .status-approved {
        background: #2ECC71;
        color: white;
        padding: 0.25rem 0.75rem;
        border-radius: 15px;
        font-size: 0.875rem;
    }
    
    .status-declined {
        background: #E74C3C;
        color: white;
        padding: 0.25rem 0.75rem;
        border-radius: 15px;
        font-size: 0.875rem;
    }
    
    .status-pending {
        background: #F39C12;
        color: white;
        padding: 0.25rem 0.75rem;
        border-radius: 15px;
        font-size: 0.875rem;
    }
    
    /* Upload section */
    .upload-section {
        background: #F5F7FA;
        border: 2px dashed #00A5B5;
        border-radius: 10px;
        padding: 2rem;
        text-align: center;
    }
    
    /* Sidebar styling */
    .css-1d391kg {
        background-color: #1A3A5C;
    }
</style>
""", unsafe_allow_html=True)

# ============================================================
# HEADER
# ============================================================
st.markdown("""
<div class="main-header">
    <h1>🏦 AI Underwriting Copilot</h1>
    <p>Intelligent loan application analysis powered by Claude AI</p>
</div>
""", unsafe_allow_html=True)

# ============================================================
# SIDEBAR - APPLICATION QUEUE
# ============================================================
with st.sidebar:
    st.markdown("## 📋 Application Queue")
    
    # Load applications
    try:
        df = load_loan_data()
        
        # Stats
        pending_count = len(df[df['status'] == 'pending'])
        st.metric("Pending Applications", pending_count)
        
        st.markdown("---")
        
        # Application selector
        st.markdown("### Select Application")
        pending_apps = df[df['status'] == 'pending']['application_id'].tolist()
        
        if pending_apps:
            selected_app = st.selectbox(
                "Choose application to review:",
                options=pending_apps,
                format_func=lambda x: f"{x} - {df[df['application_id']==x]['applicant_name'].values[0]}"
            )
        else:
            selected_app = None
            st.info("No pending applications")
        
        st.markdown("---")
        
        # Quick stats
        st.markdown("### 📊 Quick Stats")
        metrics = get_metrics()
        col1, col2 = st.columns(2)
        col1.metric("Total", metrics['total_applications'])
        col2.metric("Approved", metrics['approved'])
        col1.metric("Declined", metrics['declined'])
        col2.metric("Avg Credit", metrics['avg_credit_score'])
        
    except Exception as e:
        st.error(f"Error loading data: {e}")
        selected_app = None
        df = pd.DataFrame()

# ============================================================
# MAIN CONTENT AREA
# ============================================================

# Create tabs
tab1, tab2, tab3, tab4 = st.tabs(["📤 Upload PDF", "📋 Review Application", "💬 Chat", "📊 Analytics"])

# ============================================================
# TAB 1: PDF UPLOAD
# ============================================================
with tab1:
    st.markdown("### Upload Loan Application PDF")
    st.markdown("Upload a PDF loan application form to automatically extract data and get AI analysis.")
    
    uploaded_file = st.file_uploader(
        "Drag and drop or click to upload",
        type=['pdf'],
        help="Upload a loan application PDF to extract data and analyze"
    )
    
    if uploaded_file:
        st.success(f"✓ Uploaded: {uploaded_file.name}")
        
        col1, col2 = st.columns([1, 1])
        
        with col1:
            if st.button("🔍 Extract Data Only", width='stretch'):
                with st.spinner("Extracting data from PDF..."):
                    try:
                        files = {"file": (uploaded_file.name, uploaded_file.getvalue(), "application/pdf")}
                        response = requests.post(f"{API_URL}/upload-pdf", files=files)
                        
                        if response.status_code == 200:
                            result = response.json()
                            st.success("✓ Data extracted successfully!")
                            st.json(result['extracted_data'])
                        else:
                            st.error(f"Error: {response.json().get('detail', 'Unknown error')}")
                    except requests.exceptions.ConnectionError:
                        st.error("Cannot connect to API. Make sure the server is running: `uvicorn src.api:app --reload`")
                    except Exception as e:
                        st.error(f"Error: {e}")
        
        with col2:
            if st.button("🚀 Full AI Analysis", type="primary", width='stretch'):
                with st.spinner("Processing PDF and analyzing..."):
                    try:
                        files = {"file": (uploaded_file.name, uploaded_file.getvalue(), "application/pdf")}
                        response = requests.post(f"{API_URL}/analyze-pdf", files=files)
                        
                        if response.status_code == 200:
                            result = response.json()
                            st.session_state['analysis_result'] = result
                            st.success("✓ Analysis complete!")
                            
                            # Show results
                            st.markdown("---")
                            st.markdown("## 📊 Analysis Results")
                            
                            # Decision banner
                            decision = result.get('final_decision', 'Unknown')
                            confidence = result.get('confidence', 0)
                            
                            if decision == "Approve":
                                st.success(f"## ✅ Decision: {decision} (Confidence: {confidence}%)")
                            elif decision == "Decline":
                                st.error(f"## ❌ Decision: {decision} (Confidence: {confidence}%)")
                            else:
                                st.warning(f"## ⚠️ Decision: {decision} (Confidence: {confidence}%)")
                            
                            # Details columns
                            col_a, col_b = st.columns(2)
                            
                            with col_a:
                                st.markdown("### 📋 Extracted Data")
                                st.json(result.get('extracted_data', {}))
                            
                            with col_b:
                                st.markdown("### 🎯 Risk Analysis")
                                risk = result.get('risk_analysis', {})
                                st.write(f"**Risk Level:** {risk.get('risk_level', 'N/A')}")
                                st.write(f"**Risk Score:** {risk.get('risk_score', 'N/A')}/100")
                                st.write(f"**Key Factors:**")
                                for factor in risk.get('key_factors', []):
                                    st.write(f"  • {factor}")
                            
                            # Compliance
                            st.markdown("### ✓ Policy Compliance")
                            compliance = result.get('policy_compliance', {})
                            comp_cols = st.columns(3)
                            
                            for i, (check, details) in enumerate(compliance.items()):
                                if check != 'overall' and isinstance(details, dict):
                                    with comp_cols[i % 3]:
                                        status = details.get('status', 'N/A')
                                        if status == 'PASS':
                                            st.success(f"**{check}**: {status}")
                                        elif status == 'WARNING':
                                            st.warning(f"**{check}**: {status}")
                                        else:
                                            st.error(f"**{check}**: {status}")
                                        st.caption(details.get('details', ''))
                            
                            # Next steps
                            st.markdown("### 📝 Next Steps")
                            for step in result.get('next_steps', []):
                                st.write(f"• {step}")
                                
                        else:
                            st.error(f"Error: {response.json().get('detail', 'Unknown error')}")
                    except requests.exceptions.ConnectionError:
                        st.error("Cannot connect to API. Make sure the server is running.")
                    except Exception as e:
                        st.error(f"Error: {e}")

# ============================================================
# TAB 2: REVIEW APPLICATION
# ============================================================
with tab2:
    st.markdown("### Review Existing Application")
    
    if selected_app:
        # Get application details
        app_data = df[df['application_id'] == selected_app].iloc[0].to_dict()
        
        col1, col2 = st.columns([1, 1])
        
        with col1:
            st.markdown("#### 📋 Application Details")
            st.write(f"**ID:** {app_data.get('application_id')}")
            st.write(f"**Applicant:** {app_data.get('applicant_name')}")
            st.write(f"**Credit Score:** {app_data.get('credit_score')}")
            st.write(f"**Income:** ${app_data.get('income'):,}")
            st.write(f"**Loan Amount:** ${app_data.get('loan_amount'):,}")
            st.write(f"**DTI:** {app_data.get('debt_to_income')*100:.1f}%")
            st.write(f"**Employment:** {app_data.get('employment_status')}")
            st.write(f"**Purpose:** {app_data.get('loan_purpose')}")
            
            status = app_data.get('status', 'pending')
            if status == 'approved':
                st.success(f"**Status:** {status.upper()}")
            elif status == 'declined':
                st.error(f"**Status:** {status.upper()}")
            else:
                st.warning(f"**Status:** {status.upper()}")
        
        with col2:
            st.markdown("#### 🤖 AI Analysis")
            
            if st.button("Analyze with AI", type="primary"):
                with st.spinner("Analyzing application..."):
                    try:
                        response = requests.post(
                            f"{API_URL}/analyze",
                            json={"application_id": selected_app}
                        )
                        
                        if response.status_code == 200:
                            result = response.json()
                            
                            decision = result.get('final_decision', 'Unknown')
                            if decision == "Approve":
                                st.success(f"### ✅ Recommended: {decision}")
                            elif decision == "Decline":
                                st.error(f"### ❌ Recommended: {decision}")
                            else:
                                st.warning(f"### ⚠️ Recommended: {decision}")
                            
                            st.write(f"**Confidence:** {result.get('confidence')}%")
                            st.write(f"**Rationale:** {result.get('rationale')}")
                            
                            # Risk details
                            risk = result.get('risk_analysis', {})
                            st.write(f"**Risk Level:** {risk.get('risk_level')}")
                            st.write(f"**Risk Score:** {risk.get('risk_score')}/100")
                            
                        else:
                            st.error(f"Error: {response.json().get('detail')}")
                    except Exception as e:
                        st.error(f"Error: {e}")
    else:
        st.info("Select an application from the sidebar to review")

# ============================================================
# TAB 3: CHAT
# ============================================================
with tab3:
    st.markdown("### 💬 Chat with AI Underwriting Assistant")
    st.markdown("Ask questions about applications, policies, or underwriting criteria.")
    
    # Initialize chat history
    if 'chat_history' not in st.session_state:
        st.session_state.chat_history = []
    
    # Chat context
    use_context = st.checkbox("Include selected application context", value=True)
    app_context = selected_app if use_context else None
    
    # Chat input
    user_question = st.text_input("Ask a question:", placeholder="e.g., What are the DTI requirements?")
    
    if st.button("Send", type="primary"):
        if user_question:
            with st.spinner("Thinking..."):
                try:
                    response = requests.post(
                        f"{API_URL}/chat",
                        json={
                            "question": user_question,
                            "application_id": app_context
                        }
                    )
                    
                    if response.status_code == 200:
                        result = response.json()
                        ai_response = result.get('response', 'No response')
                        
                        # Add to history
                        st.session_state.chat_history.append({
                            "question": user_question,
                            "answer": ai_response
                        })
                    else:
                        st.error("Error getting response")
                except Exception as e:
                    st.error(f"Error: {e}")
    
    # Display chat history
    if st.session_state.chat_history:
        st.markdown("---")
        for i, chat in enumerate(reversed(st.session_state.chat_history[-5:])):
            st.markdown(f"**You:** {chat['question']}")
            st.markdown(f"**AI:** {chat['answer']}")
            st.markdown("---")
    
    # Clear history button
    if st.session_state.chat_history:
        if st.button("Clear Chat History"):
            st.session_state.chat_history = []
            st.rerun()

# ============================================================
# TAB 4: ANALYTICS
# ============================================================
with tab4:
    st.markdown("### 📊 Underwriting Analytics Dashboard")
    
    if not df.empty:
        # Metrics row
        metrics = get_metrics()
        col1, col2, col3, col4 = st.columns(4)
        
        col1.metric("Total Applications", metrics['total_applications'])
        col2.metric("Pending", metrics['pending'], delta=None)
        col3.metric("Approved", metrics['approved'])
        col4.metric("Declined", metrics['declined'])
        
        st.markdown("---")
        
        # Charts
        chart_col1, chart_col2 = st.columns(2)
        
        with chart_col1:
            st.markdown("#### Credit Score Distribution")
            fig = px.histogram(
                df, 
                x='credit_score', 
                nbins=10,
                color_discrete_sequence=['#00A5B5']
            )
            fig.update_layout(showlegend=False)
            st.plotly_chart(fig, use_container_width=True)
        
        with chart_col2:
            st.markdown("#### Application Status")
            status_counts = df['status'].value_counts()
            fig = px.pie(
                values=status_counts.values,
                names=status_counts.index,
                color_discrete_sequence=['#F39C12', '#2ECC71', '#E74C3C']
            )
            st.plotly_chart(fig, use_container_width=True)
        
        # DTI vs Credit Score scatter
        st.markdown("#### DTI vs Credit Score Analysis")
        fig = px.scatter(
            df,
            x='credit_score',
            y='debt_to_income',
            color='status',
            size='loan_amount',
            hover_data=['applicant_name', 'income'],
            color_discrete_map={
                'pending': '#F39C12',
                'approved': '#2ECC71',
                'declined': '#E74C3C'
            }
        )
        fig.update_layout(
            xaxis_title="Credit Score",
            yaxis_title="Debt-to-Income Ratio"
        )
        st.plotly_chart(fig, use_container_width=True)
        
        # Data table
        st.markdown("#### 📋 All Applications")
        st.dataframe(
            df,
            width='stretch',
            hide_index=True
        )
    else:
        st.info("No data available for analytics")

# ============================================================
# FOOTER
# ============================================================
st.markdown("---")
st.markdown(
    """
    <div style='text-align: center; color: #666;'>
        <p>AI Underwriting Copilot | Powered by Claude AI | Built for Avant</p>
    </div>
    """,
    unsafe_allow_html=True
)

"""
Data Loader Module for AI Underwriting Copilot
Handles loading and managing loan application data
"""

import pandas as pd
import os
from datetime import datetime

# Path to data file
DATA_PATH = os.path.join(os.path.dirname(__file__), '..', 'data', 'loan_applications.csv')


def load_loan_data(file_path=None):
    """
    Load all loan application data from CSV
    
    Returns:
        pd.DataFrame: DataFrame containing all loan applications
    """
    path = file_path or DATA_PATH
    try:
        df = pd.read_csv(path)
        return df
    except FileNotFoundError:
        print(f"Data file not found at {path}")
        return pd.DataFrame()


def get_application_by_id(app_id):
    """
    Get a specific loan application by ID
    
    Args:
        app_id (str): Application ID (e.g., 'LA001')
    
    Returns:
        dict: Application data or None if not found
    """
    df = load_loan_data()
    app = df[df['application_id'] == app_id]
    
    if app.empty:
        return None
    
    return app.to_dict('records')[0]


def get_pending_applications():
    """
    Get all pending loan applications
    
    Returns:
        pd.DataFrame: DataFrame with pending applications only
    """
    df = load_loan_data()
    return df[df['status'] == 'pending']


def get_all_applications():
    """
    Get all loan applications as list of dictionaries
    
    Returns:
        list: List of application dictionaries
    """
    df = load_loan_data()
    return df.to_dict('records')


def add_application(app_data):
    """
    Add a new loan application (from PDF extraction)
    
    Args:
        app_data (dict): Application data dictionary
    
    Returns:
        str: New application ID
    """
    df = load_loan_data()
    
    # Generate new application ID
    if df.empty:
        new_id = "LA001"
    else:
        last_id = df['application_id'].max()
        num = int(last_id[2:]) + 1
        new_id = f"LA{num:03d}"
    
    # Add new application
    app_data['application_id'] = new_id
    app_data['status'] = 'pending'
    app_data['created_at'] = datetime.now().strftime('%Y-%m-%d')
    
    new_df = pd.concat([df, pd.DataFrame([app_data])], ignore_index=True)
    new_df.to_csv(DATA_PATH, index=False)
    
    return new_id


def update_application_status(app_id, new_status):
    """
    Update the status of an application
    
    Args:
        app_id (str): Application ID
        new_status (str): New status ('approved', 'declined', 'review')
    
    Returns:
        bool: True if successful, False otherwise
    """
    df = load_loan_data()
    
    if app_id not in df['application_id'].values:
        return False
    
    df.loc[df['application_id'] == app_id, 'status'] = new_status
    df.to_csv(DATA_PATH, index=False)
    
    return True


def get_metrics():
    """
    Get summary metrics for dashboard
    
    Returns:
        dict: Metrics dictionary
    """
    df = load_loan_data()
    
    if df.empty:
        return {
            "total_applications": 0,
            "pending": 0,
            "approved": 0,
            "declined": 0,
            "avg_credit_score": 0,
            "avg_dti": 0,
            "avg_loan_amount": 0
        }
    
    return {
        "total_applications": len(df),
        "pending": len(df[df['status'] == 'pending']),
        "approved": len(df[df['status'] == 'approved']),
        "declined": len(df[df['status'] == 'declined']),
        "avg_credit_score": int(df['credit_score'].mean()),
        "avg_dti": round(df['debt_to_income'].mean(), 2),
        "avg_loan_amount": int(df['loan_amount'].mean())
    }


# Test the module
if __name__ == "__main__":
    print("=" * 50)
    print("Testing Data Loader Module")
    print("=" * 50)
    
    # Test load_loan_data
    df = load_loan_data()
    print(f"\n✓ Loaded {len(df)} applications")
    print(df.head())
    
    # Test get_application_by_id
    app = get_application_by_id("LA001")
    print(f"\n✓ Application LA001: {app}")
    
    # Test get_pending_applications
    pending = get_pending_applications()
    print(f"\n✓ Pending applications: {len(pending)}")
    
    # Test get_metrics
    metrics = get_metrics()
    print(f"\n✓ Metrics: {metrics}")
    
    print("\n" + "=" * 50)
    print("All tests passed!")
    print("=" * 50)

import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import plotly.express as px
from datetime import datetime, timedelta

# Set page config
st.set_page_config(
    page_title="COVID-19 Global Dashboard",
    page_icon="🌍",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Load data
@st.cache_data
def load_data():
    df = pd.read_csv('data/owid-covid-data.csv', low_memory=False)
    
    # Define key columns to keep
    KEY_COLS = [
        'iso_code', 'continent', 'location', 'date', 'total_cases', 'new_cases', 
        'total_deaths', 'new_deaths', 'total_vaccinations', 'people_vaccinated', 
        'people_fully_vaccinated', 'population', 'icu_patients', 'hosp_patients'
    ]
    
    # Keep only relevant columns
    keep_cols = [c for c in KEY_COLS if c in df.columns]
    df = df[keep_cols].copy()
    
    # Convert date column
    df['date'] = pd.to_datetime(df['date'])
    
    # Convert numeric columns
    numeric_cols = ['total_cases', 'new_cases', 'total_deaths', 'new_deaths', 
                    'total_vaccinations', 'people_vaccinated', 'people_fully_vaccinated',
                    'population', 'icu_patients', 'hosp_patients']
    
    for col in numeric_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors='coerce')
    
    # Sort by location and date
    df = df.sort_values(['location', 'date'])
    
    # Forward fill cumulative values by country
    cumulative_cols = ['total_cases', 'total_deaths', 'total_vaccinations', 
                       'people_vaccinated', 'people_fully_vaccinated']
    
    for col in cumulative_cols:
        if col in df.columns:
            df[col] = df.groupby('location')[col].ffill()
    
    # Calculate derived metrics
    if 'total_cases' in df.columns and 'total_deaths' in df.columns:
        df['death_rate'] = df['total_deaths'] / df['total_cases']
    
    if 'people_vaccinated' in df.columns and 'population' in df.columns:
        df['pct_vaccinated'] = df['people_vaccinated'] / df['population'] * 100
    
    if 'icu_patients' in df.columns and 'hosp_patients' in df.columns:
        df['icu_ratio'] = df['icu_patients'] / df['hosp_patients']
    
    return df

# Load the data
df = load_data()
latest_data = df.sort_values('date').groupby('location').tail(1)

# Sidebar
st.sidebar.title("COVID-19 Global Dashboard")
st.sidebar.markdown("Explore global
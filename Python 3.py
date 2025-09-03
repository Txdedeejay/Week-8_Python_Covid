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
    # For demo purposes, we'll create sample data since we don't have the actual file
    # In a real scenario, you would use: df = pd.read_csv('data/owid-covid-data.csv', low_memory=False)
    
    # Create sample data for demonstration
    dates = pd.date_range(start='2020-01-01', end='2023-12-31', freq='D')
    countries = ['USA', 'India', 'Brazil', 'UK', 'Germany', 'France', 'Japan', 'Australia']
    continents = ['North America', 'Asia', 'South America', 'Europe', 'Europe', 'Europe', 'Asia', 'Oceania']
    
    data = []
    for i, country in enumerate(countries):
        continent = continents[i]
        for date in dates:
            days_since_start = (date - pd.Timestamp('2020-01-01')).days
            total_cases = max(0, int(1000 * np.exp(0.05 * days_since_start) * np.random.uniform(0.8, 1.2)))
            total_deaths = max(0, int(total_cases * np.random.uniform(0.01, 0.03)))
            population = np.random.randint(30000000, 1400000000)
            
            data.append({
                'iso_code': f"ISO_{country}",
                'continent': continent,
                'location': country,
                'date': date,
                'total_cases': total_cases,
                'new_cases': np.random.randint(0, 5000),
                'total_deaths': total_deaths,
                'new_deaths': np.random.randint(0, 100),
                'total_vaccinations': max(0, int(population * 0.7 * (days_since_start/1000))),
                'people_vaccinated': max(0, int(population * 0.6 * (days_since_start/1000))),
                'people_fully_vaccinated': max(0, int(population * 0.5 * (days_since_start/1000))),
                'population': population
            })
    
    df = pd.DataFrame(data)
    
    # Convert date column
    df['date'] = pd.to_datetime(df['date'])
    
    # Convert numeric columns
    numeric_cols = ['total_cases', 'new_cases', 'total_deaths', 'new_deaths', 
                    'total_vaccinations', 'people_vaccinated', 'people_fully_vaccinated',
                    'population']
    
    for col in numeric_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors='coerce')
    
    # Sort by location and date
    df = df.sort_values(['location', 'date'])
    
    # Calculate derived metrics
    if 'total_cases' in df.columns and 'total_deaths' in df.columns:
        df['death_rate'] = df['total_deaths'] / df['total_cases']
        df['death_rate'] = df['death_rate'].replace([np.inf, -np.inf], np.nan)
    
    if 'people_vaccinated' in df.columns and 'population' in df.columns:
        df['pct_vaccinated'] = df['people_vaccinated'] / df['population'] * 100
    
    return df

# Load the data
df = load_data()
latest_data = df.sort_values('date').groupby('location').tail(1)

# Sidebar
st.sidebar.title("COVID-19 Global Dashboard")
st.sidebar.markdown("Explore global COVID-19 statistics and trends")

# Filters
st.sidebar.header("Filters")
all_continents = ['All'] + sorted(df['continent'].dropna().unique().tolist())
selected_continent = st.sidebar.selectbox("Select Continent", all_continents)

if selected_continent == 'All':
    available_countries = sorted(df['location'].unique())
else:
    available_countries = sorted(df[df['continent'] == selected_continent]['location'].unique())

selected_countries = st.sidebar.multiselect(
    "Select Countries", 
    available_countries, 
    default=available_countries[:3] if len(available_countries) > 3 else available_countries
)

date_range = st.sidebar.date_input(
    "Select Date Range",
    value=(df['date'].min().date(), df['date'].max().date()),
    min_value=df['date'].min().date(),
    max_value=df['date'].max().date()
)

# Filter data based on selections
filtered_df = df[
    (df['location'].isin(selected_countries)) & 
    (df['date'] >= pd.Timestamp(date_range[0])) & 
    (df['date'] <= pd.Timestamp(date_range[1]))
]

filtered_latest = latest_data[latest_data['location'].isin(selected_countries)]

# Main content
st.title("🌍 COVID-19 Global Dashboard")
st.markdown("Tracking the global pandemic through data visualization")

# Key metrics
st.header("Key Metrics")
col1, col2, col3, col4 = st.columns(4)

with col1:
    total_cases = filtered_latest['total_cases'].sum()
    st.metric("Total Cases", f"{total_cases:,.0f}")

with col2:
    total_deaths = filtered_latest['total_deaths'].sum()
    st.metric("Total Deaths", f"{total_deaths:,.0f}")

with col3:
    avg_death_rate = filtered_latest['death_rate'].mean() * 100
    st.metric("Average Death Rate", f"{avg_death_rate:.2f}%")

with col4:
    avg_vaccination = filtered_latest['pct_vaccinated'].mean()
    st.metric("Avg Vaccination %", f"{avg_vaccination:.1f}%")

# Time series charts
st.header("Time Series Analysis")

tab1, tab2, tab3 = st.tabs(["Cases", "Deaths", "Vaccinations"])

with tab1:
    fig_cases = px.line(
        filtered_df, 
        x='date', 
        y='new_cases', 
        color='location',
        title="New Cases Over Time",
        labels={'new_cases': 'New Cases', 'date': 'Date'}
    )
    st.plotly_chart(fig_cases, use_container_width=True)

with tab2:
    fig_deaths = px.line(
        filtered_df, 
        x='date', 
        y='new_deaths', 
        color='location',
        title="New Deaths Over Time",
        labels={'new_deaths': 'New Deaths', 'date': 'Date'}
    )
    st.plotly_chart(fig_deaths, use_container_width=True)

with tab3:
    fig_vacc = px.line(
        filtered_df, 
        x='date', 
        y='pct_vaccinated', 
        color='location',
        title="Vaccination Percentage Over Time",
        labels={'pct_vaccinated': 'Vaccination %', 'date': 'Date'}
    )
    st.plotly_chart(fig_vacc, use_container_width=True)

# Comparative analysis
st.header("Comparative Analysis")

col1, col2 = st.columns(2)

with col1:
    # Latest values comparison
    fig_bar = px.bar(
        filtered_latest,
        x='location',
        y='total_cases',
        title="Total Cases by Country",
        color='location'
    )
    st.plotly_chart(fig_bar, use_container_width=True)

with col2:
    # Death rate comparison
    fig_scatter = px.scatter(
        filtered_latest,
        x='total_cases',
        y='total_deaths',
        size='population',
        color='location',
        title="Cases vs Deaths by Country",
        hover_data=['location', 'population']
    )
    st.plotly_chart(fig_scatter, use_container_width=True)

# Data table
st.header("Detailed Data")
st.dataframe(filtered_latest[['location', 'total_cases', 'total_deaths', 'death_rate', 'pct_vaccinated', 'population']].reset_index(drop=True))

# Footer
st.markdown("---")
st.markdown("**Note:** This is a demo dashboard with sample data. For real-world analysis, use actual COVID-19 datasets.")
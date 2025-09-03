"""
run_analysis.py

A single-file Python script implementing the major parts of the project:
- Loads OWID CSV
- Cleans and preprocesses key columns
- Produces EDA plots (cases, deaths, new cases 7-day avg, vaccinations)
- Saves figures and a combined PDF report

Usage:
python run_analysis.py --csv data/owid-covid-data.csv --out reports/report.pdf

"""
import argparse
import os
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from matplotlib.backends.backend_pdf import PdfPages
from datetime import datetime, timedelta

sns.set()

KEY_COLS = [
    'iso_code', 'continent', 'location', 'date', 'total_cases', 'new_cases', 
    'total_deaths', 'new_deaths', 'total_vaccinations', 'people_vaccinated', 
    'people_fully_vaccinated', 'population', 'icu_patients', 'hosp_patients'
]

def load_and_preview(csv_path, nrows=5):
    df = pd.read_csv(csv_path, low_memory=False)
    print(f'Loaded {len(df):,} rows and {len(df.columns)} columns')
    print(df.columns.tolist())
    display = df.head(nrows)
    print(display)
    return df

def clean_df(df):
    # convert date
    df['date'] = pd.to_datetime(df['date'], errors='coerce')
    
    # keep only key cols if present
    keep = [c for c in KEY_COLS if c in df.columns]
    df = df[keep].copy()
    
    # numeric safety
    for c in ['total_cases', 'new_cases', 'total_deaths', 'new_deaths', 
              'total_vaccinations', 'people_vaccinated', 'people_fully_vaccinated',
              'population', 'icu_patients', 'hosp_patients']:
        if c in df.columns:
            df[c] = pd.to_numeric(df[c], errors='coerce')
    
    # sort and forward-fill cumulative fields per country
    df = df.sort_values(['location', 'date'])
    for c in ['total_cases', 'total_deaths', 'total_vaccinations', 
              'people_vaccinated', 'people_fully_vaccinated']:
        if c in df.columns:
            df[c] = df.groupby('location')[c].ffill()
    
    # derived fields
    if 'total_cases' in df.columns and 'total_deaths' in df.columns:
        df['death_rate'] = df['total_deaths'] / df['total_cases']
    if 'people_vaccinated' in df.columns and 'population' in df.columns:
        df['pct_vaccinated'] = df['people_vaccinated'] / df['population'] * 100
    if 'icu_patients' in df.columns and 'hosp_patients' in df.columns:
        df['icu_ratio'] = df['icu_patients'] / df['hosp_patients']
    
    return df

def select_sample_countries(df, preferred=None, n=4):
    if preferred is None:
        preferred = ['United States', 'India', 'Kenya', 'South Africa']
    available = df['location'].unique().tolist()
    chosen = [c for c in preferred if c in available]
    if len(chosen) < n:
        # grab top by population
        latest = df.sort_values('date').groupby('location').tail(1)
        toppop = latest.dropna(subset=['population']).sort_values('population', 
                                                                 ascending=False)['location'].tolist()
        for c in toppop:
            if c not in chosen and len(chosen) < n:
                chosen.append(c)
    return chosen

def get_user_input():
    """Get user input for countries and date range"""
    print("Available countries: Type a few to see options or press Enter for default")
    user_input = input("Enter countries (comma-separated) or press Enter for default: ")
    
    if user_input.strip():
        countries = [c.strip() for c in user_input.split(',')]
    else:
        countries = None
    
    print("Date range (format: YYYY-MM-DD)")
    start_date = input("Start date (or press Enter for beginning): ")
    end_date = input("End date (or press Enter for today): ")
    
    return countries, start_date, end_date

def filter_by_date_range(df, start_date, end_date):
    """Filter dataframe by date range"""
    if start_date:
        start_date = pd.to_datetime(start_date)
    else:
        start_date = df['date'].min()
    
    if end_date:
        end_date = pd.to_datetime(end_date)
    else:
        end_date = df['date'].max()
    
    return df[(df['date'] >= start_date) & (df['date'] <= end_date)]

def make_plots(df, sample_countries, out_dir='outputs'):
    os.makedirs(out_dir, exist_ok=True)
    latest_per_country = df.sort_values('date').groupby('location').tail(1)
    latest_date = df['date'].max()
    
    saved_figs = []
    
    # total cases over time
    fig, ax = plt.subplots(figsize=(12, 8))
    for country in sample_countries:
        sub = df[df['location'] == country]
        if 'total_cases' in sub.columns:
            ax.plot(sub['date'], sub['total_cases'], label=country, linewidth=2)
    ax.set_title('Total Cases Over Time', fontsize=16, fontweight='bold')
    ax.set_xlabel('Date', fontsize=12)
    ax.set_ylabel('Total Cases', fontsize=12)
    ax.legend()
    ax.grid(True, alpha=0.3)
    fn = os.path.join(out_dir, 'total_cases_sample.png')
    fig.tight_layout()
    fig.savefig(fn, dpi=150, bbox_inches='tight')
    plt.close(fig)
    saved_figs.append(fn)
    
    # total deaths over time
    if 'total_deaths' in df.columns:
        fig, ax = plt.subplots(figsize=(12, 8))
        for country in sample_countries:
            sub = df[df['location'] == country]
            if 'total_deaths' in sub.columns:
                ax.plot(sub['date'], sub['total_deaths'], label=country, linewidth=2)
        ax.set_title('Total Deaths Over Time', fontsize=16, fontweight='bold')
        ax.set_xlabel('Date', fontsize=12)
        ax.set_ylabel('Total Deaths', fontsize=12)
        ax.legend()
        ax.grid(True, alpha=0.3)
        fn = os.path.join(out_dir, 'total_deaths_sample.png')
        fig.tight_layout()
        fig.savefig(fn, dpi=150, bbox_inches='tight')
        plt.close(fig)
        saved_figs.append(fn)
    
    # 7-day avg new cases
    if 'new_cases' in df.columns:
        fig, ax = plt.subplots(figsize=(12, 8))
        for country in sample_countries:
            sub = df[df['location'] == country].copy()
            sub['new_cases_7d'] = sub['new_cases'].rolling(7, min_periods=1).mean()
            ax.plot(sub['date'], sub['new_cases_7d'], label=country, linewidth=2)
        ax.set_title('7-Day Average New Cases', fontsize=16, fontweight='bold')
        ax.set_xlabel('Date', fontsize=12)
        ax.set_ylabel('New Cases (7-Day Avg)', fontsize=12)
        ax.legend()
        ax.grid(True, alpha=0.3)
        fn = os.path.join(out_dir, 'new_cases_7d_sample.png')
        fig.tight_layout()
        fig.savefig(fn, dpi=150, bbox_inches='tight')
        plt.close(fig)
        saved_figs.append(fn)
    
    # cumulative vaccinations
    if 'total_vaccinations' in df.columns:
        fig, ax = plt.subplots(figsize=(12, 8))
        for country in sample_countries:
            sub = df[df['location'] == country]
            if 'total_vaccinations' in sub.columns:
                ax.plot(sub['date'], sub['total_vaccinations'], label=country, linewidth=2)
        ax.set_title('Cumulative Total Vaccinations', fontsize=16, fontweight='bold')
        ax.set_xlabel('Date', fontsize=12)
        ax.set_ylabel('Total Vaccinations', fontsize=12)
        ax.legend()
        ax.grid(True, alpha=0.3)
        fn = os.path.join(out_dir, 'total_vaccinations_sample.png')
        fig.tight_layout()
        fig.savefig(fn, dpi=150, bbox_inches='tight')
        plt.close(fig)
        saved_figs.append(fn)
    
    # hospitalization data if available
    if 'hosp_patients' in df.columns:
        fig, ax = plt.subplots(figsize=(12, 8))
        for country in sample_countries:
            sub = df[df['location'] == country]
            if 'hosp_patients' in sub.columns and sub['hosp_patients'].notna().any():
                ax.plot(sub['date'], sub['hosp_patients'], label=country, linewidth=2)
        ax.set_title('Hospital Patients Over Time', fontsize=16, fontweight='bold')
        ax.set_xlabel('Date', fontsize=12)
        ax.set_ylabel('Hospital Patients', fontsize=12)
        ax.legend()
        ax.grid(True, alpha=0.3)
        fn = os.path.join(out_dir, 'hosp_patients_sample.png')
        fig.tight_layout()
        fig.savefig(fn, dpi=150, bbox_inches='tight')
        plt.close(fig)
        saved_figs.append(fn)
    
    # top 10 countries by total cases (latest snapshot)
    if 'total_cases' in latest_per_country.columns:
        top10 = latest_per_country.dropna(subset=['total_cases']).sort_values('total_cases', ascending=False).head(10)
        fig, ax = plt.subplots(figsize=(12, 8))
        bars = ax.bar(range(len(top10)), top10['total_cases'])
        ax.set_title(f'Top 10 Countries by Total Cases (as of {latest_date.date()})', fontsize=16, fontweight='bold')
        ax.set_ylabel('Total Cases', fontsize=12)
        ax.set_xticks(range(len(top10)))
        ax.set_xticklabels(top10['location'], rotation=45, ha='right')
        
        # Add value labels on bars
        for i, bar in enumerate(bars):
            height = bar.get_height()
            ax.text(bar.get_x() + bar.get_width()/2., height + 0.1,
                    f'{height:,.0f}', ha='center', va='bottom', fontsize=10)
        
        fn = os.path.join(out_dir, 'top10_total_cases.png')
        fig.tight_layout()
        fig.savefig(fn, dpi=150, bbox_inches='tight')
        plt.close(fig)
        saved_figs.append(fn)
    
    return saved_figs

def save_pdf_report(saved_figs, output_pdf, latest_date):
    with PdfPages(output_pdf) as pdf:
        # title page
        fig = plt.figure(figsize=(11, 8.5))
        plt.axis('off')
        plt.text(0.5, 0.6, 'COVID-19 Global Data Tracker', fontsize=20, ha='center', fontweight='bold')
        plt.text(0.5, 0.45, f'Data source: Our World in Data\nLatest data date in file: {latest_date.date()}', 
                 fontsize=12, ha='center', linespacing=1.5)
        plt.text(0.5, 0.3, f'Report generated on: {datetime.now().date()}', fontsize=12, ha='center')
        pdf.savefig(fig)
        plt.close()
        
        # add each saved figure to pdf
        for figfile in saved_figs:
            img = plt.imread(figfile)
            fig, ax = plt.subplots(figsize=(11, 8.5))
            ax.axis('off')
            ax.imshow(img)
            pdf.savefig(fig)
            plt.close()
    
    print(f"Saved PDF report to {output_pdf}")

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--csv', required=True, help='Path to owid-covid-data.csv')
    parser.add_argument('--out', required=True, help='Output PDF path')
    parser.add_argument('--outdir', default='outputs', help='Directory to save figures')
    args = parser.parse_args()
    
    df = load_and_preview(args.csv, nrows=5)
    df = clean_df(df)
    
    # Get user input for countries and date range
    countries, start_date, end_date = get_user_input()
    df = filter_by_date_range(df, start_date, end_date)
    
    if countries:
        sample = countries
    else:
        sample = select_sample_countries(df)
    
    print(f"Analyzing data for: {', '.join(sample)}")
    
    figs = make_plots(df, sample, out_dir=args.outdir)
    latest_date = df['date'].max()
    save_pdf_report(figs, args.out, latest_date)
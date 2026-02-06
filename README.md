# Clinical Trial Immune Cell Analysis

Interactive dashboard for analyzing immune cell populations in clinical trial data.

## Project Structure

- `database.py` - Database setup and initialization
- `analysis.py` - Analysis functions and queries
- `app.py` - Streamlit interactive dashboard (main entry point)
- `cell-count.csv` - Source data file
- `clinical_trial.db` - SQLite database (generated)

## Setup

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Initialize database (if not already created):
```bash
python database.py
```

3. Run the dashboard:
```bash
streamlit run app.py
```

The dashboard will open in your browser at `http://localhost:8501`

## Features

### Part 2: Cell Frequency Analysis
- Calculates relative frequency of each cell type per sample
- Displays summary table with sample, total_count, population, count, and percentage
- Export results as CSV

### Part 3: Responder Comparison
- Compares cell population frequencies between responders and non-responders
- Statistical analysis using Mann-Whitney U test
- Boxplot visualization for each cell population
- Identifies populations with significant differences (p < 0.05)

### Part 4: Baseline Subset Analysis
- Analyzes baseline samples (time = 0) for melanoma patients treated with miraclib
- Shows sample counts by project
- Shows subject counts by response status and sex
- Full baseline sample data table

## Usage

The dashboard automatically initializes the database on first run if it doesn't exist. Navigate between tabs to access different analyses.

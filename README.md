# Clinical Trial Immune Cell Analysis

Interactive dashboard for analyzing immune cell populations in clinical trial data.

## Quick Start

1. **Install dependencies:**
```bash
pip install -r requirements.txt
```

2. **Initialize database (optional):**
```bash
python database.py
```

3. **Run the dashboard:**
```bash
streamlit run app.py
```

The dashboard will open in your browser at `http://localhost:8501`

The dashboard automatically initializes the database on first run if it doesn't exist, so you can skip step 2 if preferred.

## Dashboard

The dashboard provides three main analyses:
- **Part 2**: Cell frequency analysis with downloadable results
- **Part 3**: Statistical comparison of responders vs non-responders with visualizations
- **Part 4**: Baseline sample subset analysis

## Database Schema

### Schema Overview

The database uses a normalized relational schema with three main tables:

1. **subjects** - Patient/subject demographic and treatment information
2. **samples** - Biological sample metadata
3. **cell_counts** - Immune cell population measurements

### Table Structure

#### subjects
- `subject_id` (TEXT) - Unique identifier for each subject
- `project` (TEXT) - Project identifier
- `condition` (TEXT) - Medical condition (e.g., melanoma, carcinoma)
- `age` (INTEGER) - Patient age
- `sex` (TEXT) - Patient sex (M/F)
- `treatment` (TEXT) - Treatment administered
- `response` (TEXT) - Treatment response (yes/no)
- **Primary Key**: (subject_id, project)

#### samples
- `sample_id` (TEXT) - Unique identifier for each sample
- `subject_id` (TEXT) - Reference to subject
- `project` (TEXT) - Project identifier
- `sample_type` (TEXT) - Type of sample (e.g., PBMC)
- `time_from_treatment_start` (INTEGER) - Days since treatment start
- **Primary Key**: sample_id
- **Foreign Key**: (subject_id, project) → subjects(subject_id, project)

#### cell_counts
- `sample_id` (TEXT) - Reference to sample
- `b_cell` (INTEGER) - B cell count
- `cd8_t_cell` (INTEGER) - CD8+ T cell count
- `cd4_t_cell` (INTEGER) - CD4+ T cell count
- `nk_cell` (INTEGER) - NK cell count
- `monocyte` (INTEGER) - Monocyte count
- **Primary Key**: sample_id
- **Foreign Key**: sample_id → samples(sample_id)

### Design Rationale

#### Normalization

The schema follows third normal form (3NF) to eliminate redundancy:

- **Subject-level data** (demographics, treatment, response) is stored once per subject in the `subjects` table, avoiding duplication across multiple samples
- **Sample-level data** (sample type, time point) is separated from cell counts, allowing flexible sample metadata without affecting measurement storage
- **Cell counts** are stored separately, enabling efficient queries on measurement data

This design reduces storage requirements and maintains data consistency. For example, if a subject's age needs correction, it's updated in one place rather than across hundreds of sample rows.

#### Composite Primary Key for Subjects

The `(subject_id, project)` composite key allows:
- Same subject IDs across different projects without conflicts
- Efficient joins between subjects and samples
- Clear project-level data isolation

#### Indexing Strategy

Indexes are created on frequently queried columns:
- `idx_samples_subject`: Enables fast lookup of all samples for a subject
- `idx_samples_time`: Supports time-series analysis queries
- `idx_subjects_project`: Fast filtering by project
- `idx_subjects_treatment`: Efficient treatment-based queries
- `idx_subjects_condition`: Quick condition-based filtering
- `idx_subjects_response`: Fast response-based analysis

### Scalability Considerations

#### Handling Hundreds of Projects

The schema scales horizontally for multiple projects:
- **Project isolation**: The composite key `(subject_id, project)` ensures data integrity across projects
- **Indexed queries**: The `idx_subjects_project` index allows efficient project-level filtering without full table scans
- **Partitioning potential**: If needed, projects can be partitioned into separate databases or tables using project as a partition key

#### Handling Thousands of Samples

The normalized design efficiently handles large sample volumes:
- **Storage efficiency**: Subject metadata is stored once, not repeated per sample. For 10,000 samples from 3,500 subjects, this saves ~65% storage on subject attributes
- **Query performance**: Indexes on `samples(subject_id, project)` and `samples(time_from_treatment_start)` enable fast lookups even with millions of samples
- **Join optimization**: Foreign key relationships allow SQLite to optimize joins between tables

#### Supporting Various Analytics

The schema supports common analytical queries:

**Time-series analysis:**
```sql
SELECT time_from_treatment_start, AVG(cd8_t_cell) 
FROM samples s JOIN cell_counts c ON s.sample_id = c.sample_id
WHERE s.subject_id = 'sbj000'
GROUP BY time_from_treatment_start
```

**Treatment comparison:**
```sql
SELECT treatment, AVG(b_cell) as avg_b_cell
FROM subjects sub
JOIN samples s ON sub.subject_id = s.subject_id AND sub.project = s.project
JOIN cell_counts c ON s.sample_id = c.sample_id
GROUP BY treatment
```

**Response analysis:**
```sql
SELECT response, condition, AVG(cd4_t_cell) as avg_cd4
FROM subjects sub
JOIN samples s ON sub.subject_id = s.subject_id AND sub.project = s.project
JOIN cell_counts c ON s.sample_id = c.sample_id
WHERE time_from_treatment_start = 14
GROUP BY response, condition
```

**Project-level aggregation:**
```sql
SELECT project, COUNT(DISTINCT subject_id) as num_subjects, COUNT(sample_id) as num_samples
FROM samples
GROUP BY project
```

#### Future Extensibility

The schema can be extended without major refactoring:
- **Additional cell types**: New columns can be added to `cell_counts` table
- **Additional sample metadata**: New columns can be added to `samples` table
- **Subject attributes**: New demographic or clinical attributes can be added to `subjects` table
- **New relationships**: Junction tables can be added for many-to-many relationships (e.g., multiple treatments per subject)

#### Performance Optimization

For very large datasets (millions of samples), additional optimizations could include:
- **Materialized views**: Pre-computed aggregations for common queries
- **Partitioning**: Split `samples` table by project or time period
- **Denormalization**: For read-heavy workloads, consider denormalizing frequently joined data
- **Connection pooling**: For concurrent access, use connection pooling

### Data Integrity

Foreign key constraints ensure referential integrity:
- Samples must reference valid subjects
- Cell counts must reference valid samples
- Cascading deletes can be configured if needed (currently using RESTRICT)

This prevents orphaned records and maintains data consistency across the database.

## Code Structure

### Architecture Overview

The project follows a modular architecture with clear separation of concerns:

```
database.py  →  Database setup and data loading
analysis.py  →  Analysis functions and queries
app.py       →  Streamlit dashboard (main entry point)
```

### Design Rationale

**Separation of Concerns:**
- `database.py` is a standalone module that can be run independently to initialize the database. This keeps database logic separate from analysis logic.
- `analysis.py` contains all analysis functions, making them reusable and testable independently of the UI.
- `app.py` focuses solely on the user interface, calling functions from the other modules.

**Why This Structure:**
1. **Modularity**: Each module has a single responsibility, making the code easier to understand and maintain.
2. **Reusability**: Analysis functions can be imported and used in scripts, notebooks, or other applications.
3. **Testability**: Each module can be tested independently.
4. **Scalability**: Easy to add new analysis functions without modifying existing code.

### Module Details

#### database.py
- `create_schema(conn)`: Creates database tables and indexes
- `load_data(csv_path, db_path)`: Loads CSV data into normalized database structure
- Can be run standalone: `python database.py`

#### analysis.py
- `calculate_cell_frequencies(db_path)`: Part 2 - Calculates relative frequencies
- `compare_responders_vs_nonresponders(db_path)`: Part 3 - Statistical comparison
- `analyze_baseline_subset(db_path)`: Part 4 - Baseline analysis
- All functions return pandas DataFrames for easy manipulation

#### app.py
- Streamlit dashboard with four tabs
- Auto-initializes database on first run
- Uses `@st.cache_data` to cache database initialization
- Displays tables, visualizations, and allows CSV downloads

### Data Flow

1. **CSV → Database**: `database.py` loads CSV into normalized SQLite database
2. **Database → Analysis**: `analysis.py` queries database and performs calculations
3. **Analysis → Dashboard**: `app.py` calls analysis functions and displays results
4. **User Interaction**: User interacts with dashboard, which triggers new queries/calculations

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

## Project Structure

- `database.py` - Database setup and initialization
- `analysis.py` - Analysis functions and queries
- `app.py` - Streamlit interactive dashboard (main entry point)
- `cell-count.csv` - Source data file
- `clinical_trial.db` - SQLite database (generated, not tracked in git)
- `requirements.txt` - Python dependencies

## Usage

The dashboard automatically initializes the database on first run if it doesn't exist. Navigate between tabs to access different analyses.

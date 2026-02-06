import sqlite3
import pandas as pd
from scipy import stats
from pathlib import Path


def get_db_connection(db_path):
    return sqlite3.connect(db_path)


def calculate_cell_frequencies(db_path):
    conn = get_db_connection(db_path)
    
    query = """
        SELECT 
            sample_id as sample,
            (b_cell + cd8_t_cell + cd4_t_cell + nk_cell + monocyte) as total_count,
            'b_cell' as population,
            b_cell as count,
            ROUND(100.0 * b_cell / (b_cell + cd8_t_cell + cd4_t_cell + nk_cell + monocyte), 2) as percentage
        FROM cell_counts
        UNION ALL
        SELECT 
            sample_id,
            (b_cell + cd8_t_cell + cd4_t_cell + nk_cell + monocyte),
            'cd8_t_cell',
            cd8_t_cell,
            ROUND(100.0 * cd8_t_cell / (b_cell + cd8_t_cell + cd4_t_cell + nk_cell + monocyte), 2)
        FROM cell_counts
        UNION ALL
        SELECT 
            sample_id,
            (b_cell + cd8_t_cell + cd4_t_cell + nk_cell + monocyte),
            'cd4_t_cell',
            cd4_t_cell,
            ROUND(100.0 * cd4_t_cell / (b_cell + cd8_t_cell + cd4_t_cell + nk_cell + monocyte), 2)
        FROM cell_counts
        UNION ALL
        SELECT 
            sample_id,
            (b_cell + cd8_t_cell + cd4_t_cell + nk_cell + monocyte),
            'nk_cell',
            nk_cell,
            ROUND(100.0 * nk_cell / (b_cell + cd8_t_cell + cd4_t_cell + nk_cell + monocyte), 2)
        FROM cell_counts
        UNION ALL
        SELECT 
            sample_id,
            (b_cell + cd8_t_cell + cd4_t_cell + nk_cell + monocyte),
            'monocyte',
            monocyte,
            ROUND(100.0 * monocyte / (b_cell + cd8_t_cell + cd4_t_cell + nk_cell + monocyte), 2)
        FROM cell_counts
        ORDER BY sample, population
    """
    
    df = pd.read_sql_query(query, conn)
    conn.close()
    return df


def get_melanoma_miraclib_pbmc_data(db_path):
    conn = get_db_connection(db_path)
    
    query = """
        SELECT 
            c.sample_id,
            sub.response,
            (c.b_cell + c.cd8_t_cell + c.cd4_t_cell + c.nk_cell + c.monocyte) as total_count,
            ROUND(100.0 * c.b_cell / (c.b_cell + c.cd8_t_cell + c.cd4_t_cell + c.nk_cell + c.monocyte), 2) as b_cell_pct,
            ROUND(100.0 * c.cd8_t_cell / (c.b_cell + c.cd8_t_cell + c.cd4_t_cell + c.nk_cell + c.monocyte), 2) as cd8_t_cell_pct,
            ROUND(100.0 * c.cd4_t_cell / (c.b_cell + c.cd8_t_cell + c.cd4_t_cell + c.nk_cell + c.monocyte), 2) as cd4_t_cell_pct,
            ROUND(100.0 * c.nk_cell / (c.b_cell + c.cd8_t_cell + c.cd4_t_cell + c.nk_cell + c.monocyte), 2) as nk_cell_pct,
            ROUND(100.0 * c.monocyte / (c.b_cell + c.cd8_t_cell + c.cd4_t_cell + c.nk_cell + c.monocyte), 2) as monocyte_pct
        FROM cell_counts c
        JOIN samples s ON c.sample_id = s.sample_id
        JOIN subjects sub ON s.subject_id = sub.subject_id AND s.project = sub.project
        WHERE sub.condition = 'melanoma'
          AND sub.treatment = 'miraclib'
          AND s.sample_type = 'PBMC'
    """
    
    df = pd.read_sql_query(query, conn)
    conn.close()
    return df


def compare_responders_vs_nonresponders(db_path):
    df = get_melanoma_miraclib_pbmc_data(db_path)
    
    populations = ['b_cell', 'cd8_t_cell', 'cd4_t_cell', 'nk_cell', 'monocyte']
    results = []
    
    responders = df[df['response'] == 'yes']
    nonresponders = df[df['response'] == 'no']
    
    for pop in populations:
        col = f'{pop}_pct'
        responder_vals = responders[col].values
        nonresponder_vals = nonresponders[col].values
        
        statistic, pvalue = stats.mannwhitneyu(responder_vals, nonresponder_vals, alternative='two-sided')
        
        results.append({
            'population': pop,
            'responder_mean': responder_vals.mean(),
            'nonresponder_mean': nonresponder_vals.mean(),
            'responder_median': pd.Series(responder_vals).median(),
            'nonresponder_median': pd.Series(nonresponder_vals).median(),
            'p_value': pvalue,
            'significant': pvalue < 0.05
        })
    
    return pd.DataFrame(results), responders, nonresponders


def get_baseline_melanoma_miraclib_samples(db_path):
    conn = get_db_connection(db_path)
    
    query = """
        SELECT 
            s.sample_id,
            s.project,
            s.subject_id,
            sub.response,
            sub.sex
        FROM samples s
        JOIN subjects sub ON s.subject_id = sub.subject_id AND s.project = sub.project
        WHERE sub.condition = 'melanoma'
          AND sub.treatment = 'miraclib'
          AND s.sample_type = 'PBMC'
          AND s.time_from_treatment_start = 0
    """
    
    df = pd.read_sql_query(query, conn)
    conn.close()
    return df


def analyze_baseline_subset(db_path):
    df = get_baseline_melanoma_miraclib_samples(db_path)
    
    project_counts = df.groupby('project').size().reset_index(name='sample_count')
    
    response_counts = df.groupby('response').size().reset_index(name='subject_count')
    
    sex_counts = df.groupby('sex').size().reset_index(name='subject_count')
    
    unique_subjects_by_project = df.groupby('project')['subject_id'].nunique().reset_index(name='subject_count')
    
    unique_subjects_by_response = df.groupby('response')['subject_id'].nunique().reset_index(name='subject_count')
    
    unique_subjects_by_sex = df.groupby('sex')['subject_id'].nunique().reset_index(name='subject_count')
    
    return {
        'samples_by_project': project_counts,
        'subjects_by_response': unique_subjects_by_response,
        'subjects_by_sex': unique_subjects_by_sex,
        'total_samples': len(df),
        'total_unique_subjects': df['subject_id'].nunique()
    }

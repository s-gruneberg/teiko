import sqlite3
import csv
from pathlib import Path


def create_schema(conn):
    conn.execute("""
        CREATE TABLE IF NOT EXISTS subjects (
            subject_id TEXT NOT NULL,
            project TEXT NOT NULL,
            condition TEXT NOT NULL,
            age INTEGER NOT NULL,
            sex TEXT NOT NULL,
            treatment TEXT NOT NULL,
            response TEXT NOT NULL,
            PRIMARY KEY (subject_id, project)
        )
    """)
    
    conn.execute("""
        CREATE TABLE IF NOT EXISTS samples (
            sample_id TEXT PRIMARY KEY,
            subject_id TEXT NOT NULL,
            project TEXT NOT NULL,
            sample_type TEXT NOT NULL,
            time_from_treatment_start INTEGER NOT NULL,
            FOREIGN KEY (subject_id, project) REFERENCES subjects(subject_id, project)
        )
    """)
    
    conn.execute("""
        CREATE TABLE IF NOT EXISTS cell_counts (
            sample_id TEXT PRIMARY KEY,
            b_cell INTEGER NOT NULL,
            cd8_t_cell INTEGER NOT NULL,
            cd4_t_cell INTEGER NOT NULL,
            nk_cell INTEGER NOT NULL,
            monocyte INTEGER NOT NULL,
            FOREIGN KEY (sample_id) REFERENCES samples(sample_id)
        )
    """)
    
    conn.execute("CREATE INDEX IF NOT EXISTS idx_samples_subject ON samples(subject_id, project)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_samples_time ON samples(time_from_treatment_start)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_subjects_project ON subjects(project)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_subjects_treatment ON subjects(treatment)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_subjects_condition ON subjects(condition)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_subjects_response ON subjects(response)")
    
    conn.commit()


def load_data(csv_path, db_path):
    conn = sqlite3.connect(db_path)
    create_schema(conn)
    
    seen_subjects = set()
    
    with open(csv_path, 'r') as f:
        reader = csv.DictReader(f)
        
        for row in reader:
            subject_key = (row['subject'], row['project'])
            
            if subject_key not in seen_subjects:
                conn.execute("""
                    INSERT OR REPLACE INTO subjects 
                    (subject_id, project, condition, age, sex, treatment, response)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (
                    row['subject'],
                    row['project'],
                    row['condition'],
                    int(row['age']),
                    row['sex'],
                    row['treatment'],
                    row['response']
                ))
                seen_subjects.add(subject_key)
            
            conn.execute("""
                INSERT OR REPLACE INTO samples 
                (sample_id, subject_id, project, sample_type, time_from_treatment_start)
                VALUES (?, ?, ?, ?, ?)
            """, (
                row['sample'],
                row['subject'],
                row['project'],
                row['sample_type'],
                int(row['time_from_treatment_start'])
            ))
            
            conn.execute("""
                INSERT OR REPLACE INTO cell_counts 
                (sample_id, b_cell, cd8_t_cell, cd4_t_cell, nk_cell, monocyte)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                row['sample'],
                int(row['b_cell']),
                int(row['cd8_t_cell']),
                int(row['cd4_t_cell']),
                int(row['nk_cell']),
                int(row['monocyte'])
            ))
    
    conn.commit()
    conn.close()


if __name__ == "__main__":
    csv_path = Path(__file__).parent / "cell-count.csv"
    db_path = Path(__file__).parent / "clinical_trial.db"
    
    load_data(csv_path, db_path)
    print(f"Database created at {db_path}")

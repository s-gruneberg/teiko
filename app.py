import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path
import database
import analysis

st.set_page_config(page_title="Clinical Trial Analysis", layout="wide")

DB_PATH = Path(__file__).parent / "clinical_trial.db"
CSV_PATH = Path(__file__).parent / "cell-count.csv"


@st.cache_data
def initialize_database():
    if not DB_PATH.exists():
        database.load_data(CSV_PATH, DB_PATH)
        return True
    return False


def main():
    st.title("Clinical Trial Immune Cell Analysis")
    
    if initialize_database():
        st.success("Database initialized successfully!")
    
    tab1, tab2, tab3, tab4 = st.tabs([
        "Part 2: Cell Frequency Analysis",
        "Part 3: Responder Comparison",
        "Part 4: Baseline Subset Analysis",
        "About"
    ])
    
    with tab1:
        st.header("Cell Population Frequencies")
        st.write("Relative frequency of each cell type in each sample")
        
        freq_df = analysis.calculate_cell_frequencies(DB_PATH)
        
        st.dataframe(freq_df, use_container_width=True)
        
        st.download_button(
            label="Download as CSV",
            data=freq_df.to_csv(index=False),
            file_name="cell_frequencies.csv",
            mime="text/csv"
        )
    
    with tab2:
        st.header("Responder vs Non-Responder Analysis")
        st.write("Comparing cell population frequencies for melanoma patients treated with miraclib (PBMC samples only)")
        
        stats_df, responders_df, nonresponders_df = analysis.compare_responders_vs_nonresponders(DB_PATH)
        
        st.subheader("Statistical Summary")
        
        display_df = stats_df[['population', 'responder_mean', 'nonresponder_mean', 'p_value', 'significant']].copy()
        display_df.columns = ['Population', 'Responder Mean (%)', 'Non-Responder Mean (%)', 'p-value', 'Significant']
        display_df['Responder Mean (%)'] = display_df['Responder Mean (%)'].round(2)
        display_df['Non-Responder Mean (%)'] = display_df['Non-Responder Mean (%)'].round(2)
        display_df['p-value'] = display_df['p-value'].round(4)
        
        st.dataframe(display_df, use_container_width=True)
        
        significant = stats_df[stats_df['significant'] == True]
        if len(significant) > 0:
            st.success(f"**Significant differences found in: {', '.join(significant['population'].tolist())}** (p < 0.05)")
        else:
            st.info("No significant differences found (p < 0.05)")
        
        st.subheader("Boxplot Comparison")
        
        populations = ['b_cell', 'cd8_t_cell', 'cd4_t_cell', 'nk_cell', 'monocyte']
        
        plot_data = []
        for pop in populations:
            col = f'{pop}_pct'
            for _, row in responders_df.iterrows():
                plot_data.append({
                    'population': pop,
                    'percentage': row[col],
                    'response': 'Responder'
                })
            for _, row in nonresponders_df.iterrows():
                plot_data.append({
                    'population': pop,
                    'percentage': row[col],
                    'response': 'Non-Responder'
                })
        
        plot_df = pd.DataFrame(plot_data)
        
        fig, ax = plt.subplots(figsize=(12, 6))
        sns.boxplot(data=plot_df, x='population', y='percentage', hue='response', ax=ax)
        ax.set_title('Cell Population Frequencies: Responders vs Non-Responders')
        ax.set_xlabel('Cell Population')
        ax.set_ylabel('Relative Frequency (%)')
        plt.xticks(rotation=45)
        st.pyplot(fig)
    
    with tab3:
        st.header("Baseline Sample Analysis")
        st.write("Melanoma PBMC samples at baseline (time = 0) treated with miraclib")
        
        baseline_analysis = analysis.analyze_baseline_subset(DB_PATH)
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("Samples by Project")
            st.dataframe(baseline_analysis['samples_by_project'], use_container_width=True)
            
            st.subheader("Subjects by Response")
            st.dataframe(baseline_analysis['subjects_by_response'], use_container_width=True)
        
        with col2:
            st.subheader("Subjects by Sex")
            st.dataframe(baseline_analysis['subjects_by_sex'], use_container_width=True)
            
            st.metric("Total Samples", baseline_analysis['total_samples'])
            st.metric("Total Unique Subjects", baseline_analysis['total_unique_subjects'])
        
        baseline_df = analysis.get_baseline_melanoma_miraclib_samples(DB_PATH)
        st.subheader("Full Baseline Sample Data")
        st.dataframe(baseline_df, use_container_width=True)
    
    with tab4:
        st.header("About")
        st.write("""
        This dashboard provides analysis of clinical trial data for immune cell populations.
        
        **Part 2**: Calculates relative frequencies of each cell type per sample.
        
        **Part 3**: Statistical comparison of responders vs non-responders for melanoma patients 
        treated with miraclib, including boxplots and significance testing.
        
        **Part 4**: Analysis of baseline samples (time = 0) for melanoma patients treated with miraclib.
        """)


if __name__ == "__main__":
    main()

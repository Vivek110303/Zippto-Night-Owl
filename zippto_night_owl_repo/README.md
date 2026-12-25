# Zippto Night Owl

    pip install -r requirements.txt
    python pipeline.py        # cleans data, answers Q1-Q12, writes dashboard data
    python report/build.py    # report.pdf and cfo_memo.pdf
    streamlit run app.py

`sql/01_clean.sql` cleaning and margin, `sql/02_questions.sql` the 12 queries, `experiment.py`, `bonus.py`, `app.py`.
Put the raw CSV and JSON files in `data/` to rerun the pipeline.

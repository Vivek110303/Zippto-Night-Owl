import duckdb, re
con = duckdb.connect()
con.execute(open('sql/01_clean.sql').read())
QUERIES = {}
for block in re.split(r'^-- (?=Q\d+)', open('sql/02_questions.sql').read(), flags=re.M)[1:]:
    name, sql = block.split('\n', 1)
    QUERIES[name] = sql.strip()
if __name__ == '__main__':
    for k, q in QUERIES.items():
        print('==', k); print(con.sql(q).df().to_string(index=False))
    con.sql("COPY orders TO 'data/orders_clean.parquet' (FORMAT parquet, COMPRESSION zstd)")
    con.sql("COPY empty_nights TO 'data/empty_nights.csv'")

"""Run the SQL pipeline and print answers. Usage: python3 -I run_sql.py"""
import duckdb, re, pathlib
c = duckdb.connect('zippto.duckdb')
c.execute(pathlib.Path('sql/00_clean.sql').read_text())
parts = re.split(r'^-- (Q\d+)\s*$', pathlib.Path('sql/01_questions.sql').read_text(), flags=re.M)
for i in range(1, len(parts), 2):
    print(f"\n== {parts[i]}"); print(c.execute(parts[i+1]).fetchdf().to_string(index=False))

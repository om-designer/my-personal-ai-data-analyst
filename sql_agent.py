import ollama
import pandas as pd
import re

from database import get_connection


def generate_sql(question, database_name, schema_map):

    # Convert schema_map into readable schema information
    if isinstance(schema_map, dict):
        schema_info = ""

        for table_name, columns in schema_map.items():

            if isinstance(columns, (list, tuple, set)):
                column_info = ", ".join(str(col) for col in columns)

            elif isinstance(columns, dict):
                column_info = ", ".join(str(col) for col in columns.keys())

            else:
                column_info = str(columns)

            schema_info += f"\nTable: {table_name}\nColumns: {column_info}\n"

    else:
        schema_info = str(schema_map)

    prompt = f"""
You are an expert MySQL SQL assistant.

Database: {database_name}

Available Database Schema:
{schema_info}

User Question:
{question}

Rules:
- Generate only valid MySQL SELECT queries.
- You may use WITH clauses for SELECT queries.
- Use only tables and columns present in the provided schema.
- Do not generate INSERT, UPDATE, DELETE, DROP, ALTER, CREATE,
  TRUNCATE, REPLACE, GRANT, REVOKE, or other modifying statements.
- Do not generate multiple SQL statements.
- Do not explain the query.
- Return only SQL.

Advanced SQL Rules:
- Use window functions such as ROW_NUMBER(), RANK(),
  DENSE_RANK(), and SUM() OVER() when appropriate.
- For ranking within groups, use PARTITION BY.
- Do not add GROUP BY when using window functions unless
  aggregation is explicitly required.
- Never mix non-aggregated columns with aggregate functions
  incorrectly.
- For top N records within each group, use a subquery or CTE
  with ROW_NUMBER() and filter the rank.
- For top N records overall, use ORDER BY and LIMIT.
- Use GROUP BY only when calculating grouped aggregates.
- Use correct aliases for calculated columns.
- Ensure all columns in SELECT, WHERE, GROUP BY and ORDER BY
  exist in the provided schema.
- Prefer simple and efficient SQL queries.
- Follow MySQL 8.0 syntax.
"""

    response = ollama.chat(
        model="llama3.2:3b",
        messages=[
            {"role": "user", "content": prompt}
        ]
    )

    query = response["message"]["content"].strip()

    # Remove Markdown SQL code blocks
    query = re.sub(
        r"```(?:sql)?",
        "",
        query,
        flags=re.IGNORECASE
    ).strip()

    query = query.rstrip(";").strip()

    # Allow SELECT or WITH (CTE)
    if not re.match(r"^(SELECT|WITH)\b", query, re.IGNORECASE):
        raise ValueError("Only SELECT queries are allowed.")

    # Reject multiple SQL statements
    if ";" in query:
        raise ValueError("Multiple SQL statements are not allowed.")

    # Reject dangerous SQL keywords
    forbidden_pattern = re.compile(
        r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|CREATE|TRUNCATE|"
        r"REPLACE|GRANT|REVOKE|CALL|EXECUTE|LOAD|OUTFILE|INFILE)\b",
        re.IGNORECASE
    )

    if forbidden_pattern.search(query):
        raise ValueError("Unsafe SQL query detected.")

    return query


def execute_sql(query, database_name):

    query = query.strip().rstrip(";").strip()

    if not re.match(r"^(SELECT|WITH)\b", query, re.IGNORECASE):
        raise ValueError("Only SELECT queries are allowed.")

    if ";" in query:
        raise ValueError("Multiple SQL statements are not allowed.")

    forbidden_pattern = re.compile(
        r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|CREATE|TRUNCATE|"
        r"REPLACE|GRANT|REVOKE|CALL|EXECUTE|LOAD|OUTFILE|INFILE)\b",
        re.IGNORECASE
    )

    if forbidden_pattern.search(query):
        raise ValueError("Unsafe SQL query detected.")

    conn = get_connection(database_name)

    try:
        df = pd.read_sql(query, conn)
        return df

    finally:
        conn.close()
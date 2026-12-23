import mysql.connector
import streamlit as st


def get_connection(database=None):

    config = {
        "host": st.secrets["mysql"]["host"],
        "user": st.secrets["mysql"]["user"],
        "password": st.secrets["mysql"]["password"]
    }

    # Use the selected database
    selected_db = database or st.secrets["mysql"].get("database")

    if selected_db:
        config["database"] = selected_db

    return mysql.connector.connect(**config)


def get_databases():
    conn = get_connection()

    try:
        cursor = conn.cursor()
        cursor.execute("SHOW DATABASES")

        databases = [
            row[0] for row in cursor.fetchall()
            if row[0] not in (
                "information_schema",
                "mysql",
                "performance_schema",
                "sys"
            )
        ]

        cursor.close()
        return databases

    finally:
        conn.close()


def get_tables(database=None):
    conn = get_connection(database)

    try:
        cursor = conn.cursor()
        cursor.execute("SHOW TABLES")

        tables = [row[0] for row in cursor.fetchall()]

        cursor.close()
        return tables

    finally:
        conn.close()


def get_columns(table_name, database=None):
    conn = get_connection(database)

    try:
        cursor = conn.cursor()

        cursor.execute(
            f"DESCRIBE `{table_name.replace('`', '``')}`"
        )

        columns = [row[0] for row in cursor.fetchall()]

        cursor.close()
        return columns

    finally:
        conn.close()
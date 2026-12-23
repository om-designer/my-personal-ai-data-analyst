# ==========================================
# STEP 26: AI DATA ANALYST WITH AUTOMATIC EDA
# ==========================================

import streamlit as st
import ollama
import pandas as pd
import json
import io
from datetime import datetime
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
import smtplib
from email.message import EmailMessage
from tavily import TavilyClient
from sql_agent import generate_sql, execute_sql
from database import get_databases, get_tables, get_columns, get_connection
import re
# ------------------------------------------
# APP CONFIGURATION
# ------------------------------------------

st.set_page_config(
    page_title="My AI Data Analyst",
    page_icon="🤖",
    layout="wide"
)

st.title("🤖 My Personal AI Data Analyst")
st.caption("Powered by Python, Ollama and Llama 3.2")

# ------------------------------------------
# DATASET UPLOAD
# ------------------------------------------

uploaded_file = st.file_uploader(
    "Upload your CSV dataset",
    type=["csv"]
)


# ------------------------------------------
# STEP 29: CREATE PDF BUSINESS REPORT
# ------------------------------------------
def create_pdf_report(dataframe, insights_text=""):
    """Build a downloadable PDF report from the currently analyzed dataframe."""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=40,
        leftMargin=40,
        topMargin=42,
        bottomMargin=42
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "ReportTitle", parent=styles["Title"], alignment=TA_CENTER,
        textColor=colors.HexColor("#163A5F"), spaceAfter=12
    )
    section_style = ParagraphStyle(
        "SectionHeading", parent=styles["Heading2"],
        textColor=colors.HexColor("#163A5F"), spaceBefore=12, spaceAfter=6
    )
    body_style = styles["BodyText"]
    story = []

    story.append(Paragraph("AI DATA ANALYST — BUSINESS REPORT", title_style))
    story.append(Paragraph(
        f"Generated on: {datetime.now().strftime('%d %B %Y, %I:%M %p')}",
        body_style
    ))
    story.append(Spacer(1, 12))

    # Dataset overview
    story.append(Paragraph("1. Dataset Overview", section_style))
    overview = [
        ["Metric", "Value"],
        ["Rows analyzed", f"{len(dataframe):,}"],
        ["Columns", f"{len(dataframe.columns):,}"],
        ["Missing values", f"{int(dataframe.isna().sum().sum()):,}"],
        ["Duplicate rows", f"{int(dataframe.duplicated().sum()):,}"],
    ]
    overview_table = Table(overview, colWidths=[3.2 * inch, 2.4 * inch], repeatRows=1)
    overview_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#163A5F")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.whitesmoke, colors.white]),
        ("PADDING", (0, 0), (-1, -1), 7),
    ]))
    story.append(overview_table)

    # Missing values breakdown
    story.append(Paragraph("2. Data Quality — Missing Values", section_style))
    missing = dataframe.isna().sum()
    missing_rows = [["Column", "Missing values"]]
    missing_found = False
    for col, count in missing.items():
        if int(count) > 0:
            missing_rows.append([str(col), f"{int(count):,}"])
            missing_found = True
    if not missing_found:
        missing_rows.append(["No missing values found", "0"])
    missing_table = Table(missing_rows, colWidths=[3.8 * inch, 1.8 * inch], repeatRows=1)
    missing_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#163A5F")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("PADDING", (0, 0), (-1, -1), 6),
    ]))
    story.append(missing_table)

    # Numeric summaries
    story.append(Paragraph("3. Numeric Summary", section_style))
    numeric_df = dataframe.select_dtypes(include="number")
    if not numeric_df.empty:
        desc = numeric_df.describe().transpose()
        summary_rows = [["Column", "Count", "Mean", "Median", "Min", "Max"]]
        for col in desc.index:
            series = numeric_df[col].dropna()
            summary_rows.append([
                str(col)[:35], f"{int(series.count()):,}",
                f"{series.mean():.2f}" if not series.empty else "N/A",
                f"{series.median():.2f}" if not series.empty else "N/A",
                f"{series.min():.2f}" if not series.empty else "N/A",
                f"{series.max():.2f}" if not series.empty else "N/A",
            ])
        numeric_table = Table(summary_rows, colWidths=[1.65*inch, .7*inch, .8*inch, .8*inch, .75*inch, .75*inch], repeatRows=1)
        numeric_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#163A5F")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("PADDING", (0, 0), (-1, -1), 5),
        ]))
        story.append(numeric_table)
    else:
        story.append(Paragraph("No numeric columns available.", body_style))

    # Fraud summary, if a recognized flag exists
    fraud_col = next((c for c in dataframe.columns if c.lower().strip() in ["is_fraud", "fraud", "fraud_flag"]), None)
    if fraud_col:
        story.append(Paragraph("4. Fraud Analysis", section_style))
        fraud_values = pd.to_numeric(dataframe[fraud_col], errors="coerce")
        valid = int(fraud_values.notna().sum())
        fraud_count = int((fraud_values == 1).sum())
        nonfraud_count = int((fraud_values == 0).sum())
        fraud_rate = (fraud_count / valid * 100) if valid else 0
        fraud_rows = [
            ["Metric", "Value"],
            ["Fraud transactions", f"{fraud_count:,}"],
            ["Non-fraud transactions", f"{nonfraud_count:,}"],
            ["Valid fraud-status rows", f"{valid:,}"],
            ["Fraud rate among valid statuses", f"{fraud_rate:.2f}%"],
        ]
        fraud_table = Table(fraud_rows, colWidths=[3.2*inch, 2.4*inch], repeatRows=1)
        fraud_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#163A5F")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("PADDING", (0, 0), (-1, -1), 6),
        ]))
        story.append(fraud_table)

    # AI insights (use paragraph wrapping and escape special characters)
    if insights_text:
        story.append(Paragraph("5. AI Business Insights & Recommendations", section_style))
        for line in insights_text.splitlines():
            cleaned = (line.strip().replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))
            if cleaned:
                story.append(Paragraph(cleaned, body_style))
                story.append(Spacer(1, 4))
    else:
        story.append(Paragraph(
            "AI insights were not generated before this report was created.", body_style
        ))

    story.append(Spacer(1, 14))
    story.append(Paragraph(
        "Note: This report summarizes the data currently loaded and filtered in the app. "
        "AI recommendations should be reviewed before business decisions.",
        styles["Italic"]
    ))

    doc.build(story)
    buffer.seek(0)
    return buffer.getvalue()


# ------------------------------------------
# DATA ANALYSIS TOOL
# ------------------------------------------

def analyze_dataframe(
    df,
    operation,
    column=None,
    value=None,
    top_n=10
):

    # STEP 26.1: CHECK DATASET ROW COUNT
    if operation == "row_count":
        return {
            "total_rows": len(df)
        }

    # STEP 26.2: CHECK DATASET COLUMN COUNT
    if operation == "column_count":
        return {
            "total_columns": len(df.columns)
        }

    # STEP 26.3: RETURN COLUMN NAMES
    if operation == "columns":
        return {
            "columns": list(df.columns)
        }

    # --------------------------------------
    # STEP 26.4: AUTOMATIC EDA REPORT
    # --------------------------------------

    if operation == "automatic_eda":

        # Missing values
        missing_values = {
            col: int(count)
            for col, count in df.isnull().sum().items()
            if count > 0
        }

        total_missing_values = int(
            df.isnull().sum().sum()
        )

        # Duplicate rows
        duplicate_rows = int(
            df.duplicated().sum()
        )

        # Numeric column statistics
        numeric_df = df.select_dtypes(
            include="number"
        )

        numeric_summary = {}

        for col in numeric_df.columns:

            numeric_series = numeric_df[col]

            numeric_summary[col] = {
                "count": int(numeric_series.count()),
                "mean": round(
                    float(numeric_series.mean()), 2
                ),
                "median": round(
                    float(numeric_series.median()), 2
                ),
                "minimum": round(
                    float(numeric_series.min()), 2
                ),
                "maximum": round(
                    float(numeric_series.max()), 2
                ),
                "missing_values": int(
                    numeric_series.isnull().sum()
                )
            }

        # Fraud analysis
        fraud_analysis = {}

        if "is_fraud" in df.columns:

            fraud_count = int(
                (df["is_fraud"] == 1).sum()
            )

            total_rows = len(df)

            fraud_percentage = (
                (fraud_count / total_rows) * 100
                if total_rows > 0 else 0
            )

            fraud_analysis = {
                "total_fraud_transactions": fraud_count,
                "fraud_percentage": round(
                    fraud_percentage, 2
                )
            }

        # Data quality summary
        data_quality = {
            "total_rows": len(df),
            "total_columns": len(df.columns),
            "total_missing_values": total_missing_values,
            "duplicate_rows": duplicate_rows,
            "columns_with_missing_values": missing_values
        }

        return {
            "data_quality": data_quality,
            "numeric_summary": numeric_summary,
            "fraud_analysis": fraud_analysis
        }

    # --------------------------------------
    # STEP 26.5: VALIDATE COLUMN
    # --------------------------------------

    if column not in df.columns:
        return {
            "error": f"Column '{column}' does not exist."
        }

    series = df[column]

    # --------------------------------------
    # STEP 26.6: NUMERIC STATISTICS
    # --------------------------------------

    if operation == "numeric_summary":

        numeric_series = pd.to_numeric(
            series,
            errors="coerce"
        )

        return {
            "column": column,
            "count": int(numeric_series.count()),
            "mean": round(
                float(numeric_series.mean()), 2
            ),
            "median": round(
                float(numeric_series.median()), 2
            ),
            "minimum": round(
                float(numeric_series.min()), 2
            ),
            "maximum": round(
                float(numeric_series.max()), 2
            ),
            "sum": round(
                float(numeric_series.sum()), 2
            ),
            "missing_values": int(
                series.isna().sum()
            )
        }

    # --------------------------------------
    # STEP 26.7: COUNT MATCHING VALUES
    # --------------------------------------

    if operation == "count_value":

        matched = (
            series.astype(str).str.strip().str.lower()
            == str(value).strip().lower()
        )

        return {
            "column": column,
            "value": value,
            "count": int(matched.sum())
        }

    # --------------------------------------
    # STEP 26.8: FIND TOP VALUES
    # --------------------------------------

    if operation == "top_values":

        result = series.value_counts(
            dropna=False
        ).head(
            max(1, min(int(top_n), 50))
        )

        return {
            "column": column,
            "top_values": {
                str(key): int(count)
                for key, count in result.items()
            }
        }

    # --------------------------------------
    # STEP 26.9: UNIQUE VALUE COUNT
    # --------------------------------------

    if operation == "unique_count":

        return {
            "column": column,
            "unique_values": int(
                series.nunique()
            )
        }

    return {
        "error": "Unsupported operation."
    }


# ------------------------------------------
# STEP 26.10: TOOL DEFINITION FOR OLLAMA
# ------------------------------------------

tools = [
    {
        "type": "function",
        "function": {
            "name": "analyze_dataframe",
            "description": (
                "Analyze the uploaded dataframe using exact Python calculations. "
                "Use automatic_eda for missing values, duplicate rows, "
                "numeric statistics, data quality summary and fraud percentage. "
                "Other operations include row_count, column_count, columns, "
                "numeric_summary, count_value, top_values and unique_count."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "operation": {
                        "type": "string",
                        "enum": [
                            "row_count",
                            "column_count",
                            "columns",
                            "numeric_summary",
                            "count_value",
                            "top_values",
                            "unique_count",
                            "automatic_eda"
                        ]
                    },
                    "column": {
                        "type": "string",
                        "description": (
                            "Exact column name from the dataset."
                        )
                    },
                    "value": {
                        "type": "string",
                        "description": (
                            "Value to search for in a column."
                        )
                    },
                    "top_n": {
                        "type": "integer",
                        "description": (
                            "Number of top values to return."
                        )
                    }
                },
                "required": ["operation"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "web_search",
            "description": (
                "Search the web for current, latest, or external information "
                "that is not available in the uploaded dataset. Return source "
                "titles, URLs, and short content snippets."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "A clear web search query."
                    }
                },
                "required": ["query"]
            }
        }
    }
]

def web_search(query):
    try:
        tavily = TavilyClient(
            api_key=st.secrets["TAVILY_API_KEY"]
        )

        response = tavily.search(
            query=query,
            max_results=5
        )

        results = []

        for result in response["results"]:
            results.append({
                "title": result["title"],
                "url": result["url"],
                "content": result["content"]
            })

        return results

    except Exception as e:
        return f"Web search error: {e}"

# ------------------------------------------
# STEP 26.11: DISPLAY DATASET
# ------------------------------------------

def send_email_report(receiver_email, pdf_bytes):
    sender_email = st.secrets["email"]["sender_email"]
    app_password = st.secrets["email"]["app_password"]

    msg = EmailMessage()
    msg["Subject"] = "AI Data Analyst - Business Report"
    msg["From"] = sender_email
    msg["To"] = receiver_email

    msg.set_content("""
Hello,

Please find attached your AI Data Analyst Business Report.

Regards,
AI Data Analyst Agent
""")

    msg.add_attachment(
        pdf_bytes,
        maintype="application",
        subtype="pdf",
        filename="AI_Data_Analyst_Report.pdf"
    )

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
        server.login(sender_email, app_password)
        server.send_message(msg)

if uploaded_file is not None:

    try:

        df = pd.read_csv(uploaded_file)

        st.success(
            "Dataset uploaded successfully!"
        )

        st.subheader("Dataset Preview")

        st.dataframe(
            df.head(10),
            use_container_width=True
        )

        st.subheader("Dataset Information")

        col1, col2 = st.columns(2)

        with col1:
            st.metric(
                "Total Rows",
                df.shape[0]
            )

        with col2:
            st.metric(
                "Total Columns",
                df.shape[1]
            )

        # ----------------------------------
        # STEP 27: INTERACTIVE DATA VISUALIZATION DASHBOARD
        # ----------------------------------

        st.subheader("📊 Interactive Visualization Dashboard")

        # STEP 27.1: CREATE FILTERS
        filtered_df = df.copy()

        filter_col1, filter_col2, filter_col3 = st.columns(3)

        # City filter
        city_column = next(
            (
                col for col in df.columns
                if col.lower() == "city"
            ),
            None
        )

        with filter_col1:

            if city_column:

                city_options = ["All"] + sorted(
                    df[city_column].dropna().astype(str).unique().tolist()
                )

                selected_city = st.selectbox(
                    "Filter by City",
                    city_options,
                    key="dashboard_city_filter"
                )

                if selected_city != "All":

                    filtered_df = filtered_df[
                        filtered_df[city_column].astype(str) == selected_city
                    ]

            else:
                st.caption(
                    "City filter unavailable: no city column found."
                )

        # Fraud filter
        fraud_column = next(
            (
                col for col in df.columns
                if col.lower() == "is_fraud"
            ),
            None
        )

        with filter_col2:

            if fraud_column:

                fraud_options = {
                    "All transactions": "All",
                    "Non-fraud (0)": 0,
                    "Fraud (1)": 1
                }

                selected_fraud = st.selectbox(
                    "Filter by Fraud Status",
                    list(fraud_options.keys()),
                    key="dashboard_fraud_filter"
                )

                fraud_value = fraud_options[selected_fraud]

                if fraud_value != "All":

                    filtered_df = filtered_df[
                        pd.to_numeric(
                            filtered_df[fraud_column],
                            errors="coerce"
                        ) == fraud_value
                    ]

            else:
                st.caption(
                    "Fraud filter unavailable: no is_fraud column found."
                )

        # Amount range filter
        amount_column = next(
            (
                col for col in df.columns
                if col.lower() in [
                    "amt",
                    "amount",
                    "transaction_amount"
                ]
            ),
            None
        )

        with filter_col3:

            if amount_column:

                numeric_amounts = pd.to_numeric(
                    df[amount_column],
                    errors="coerce"
                ).dropna()

                if not numeric_amounts.empty:

                    amount_min = float(numeric_amounts.min())
                    amount_max = float(numeric_amounts.max())

                    if amount_min < amount_max:

                        selected_amount_range = st.slider(
                            "Transaction Amount Range",
                            min_value=amount_min,
                            max_value=amount_max,
                            value=(amount_min, amount_max),
                            key="dashboard_amount_filter"
                        )

                        filtered_amounts = pd.to_numeric(
                            filtered_df[amount_column],
                            errors="coerce"
                        )

                        filtered_df = filtered_df[
                            filtered_amounts.between(
                                selected_amount_range[0],
                                selected_amount_range[1]
                            )
                        ]

                    else:
                        st.caption(
                            "Amount filter unavailable: only one distinct amount."
                        )

            else:
                st.caption(
                    "Amount filter unavailable: no amount column found."
                )

        st.caption(
            f"Dashboard and chat currently use {len(filtered_df):,} rows "
            f"out of {len(df):,} total rows, based on selected filters."
        )

        # STEP 27.2: FRAUD VS NON-FRAUD CHART
        if fraud_column:

            st.markdown("#### Fraud vs Non-Fraud Transactions")

            fraud_chart_data = (
                filtered_df[fraud_column]
                .value_counts(dropna=False)
                .rename_axis("Fraud Status")
                .to_frame("Transactions")
            )

            fraud_chart_data.index = fraud_chart_data.index.map(
                lambda x: "Fraud" if str(x) == "1" else (
                    "Non-Fraud" if str(x) == "0" else str(x)
                )
            )

            st.bar_chart(
                fraud_chart_data,
                use_container_width=True
            )

        # STEP 27.3: TRANSACTION AMOUNT HISTOGRAM
        if amount_column:

            st.markdown("#### Transaction Amount Distribution")

            amount_values = pd.to_numeric(
                filtered_df[amount_column],
                errors="coerce"
            ).dropna()

            if not amount_values.empty:

                bins_count = min(
                    20,
                    max(5, int(amount_values.nunique()))
                )

                amount_bins = pd.cut(
                    amount_values,
                    bins=bins_count,
                    include_lowest=True
                )

                histogram_data = (
                    amount_bins.value_counts().sort_index()
                )

                histogram_data.index = histogram_data.index.astype(str)

                histogram_data = (
                    histogram_data.rename("Transactions").to_frame()
                )

                st.bar_chart(
                    histogram_data,
                    use_container_width=True
                )

        # STEP 27.4: TOP 10 CITIES CHART
        if city_column:

            st.markdown("#### Top 10 Cities by Transaction Count")

            top_cities = (
                filtered_df[city_column]
                .astype(str)
                .value_counts()
                .head(10)
                .sort_values(ascending=True)
                .rename("Transactions")
                .to_frame()
            )

            st.bar_chart(
                top_cities,
                use_container_width=True
            )

        # STEP 27.5: USE FILTERED DATA FOR AI CHAT ANALYSIS
        df = filtered_df.copy()

        # ----------------------------------
        # STEP 28: AI-GENERATED BUSINESS INSIGHTS
        # ----------------------------------

        st.subheader("💡 AI Business Insights & Recommendations")

        st.caption(
            "Generate evidence-based insights from the currently filtered dataset."
        )

        # STEP 28.1: CALCULATE BUSINESS FACTS
        def build_business_facts(dataframe):

            facts = {
                "rows_analyzed": int(len(dataframe)),
                "columns_analyzed": int(len(dataframe.columns)),
                "missing_values_total": int(
                    dataframe.isna().sum().sum()
                ),
                "duplicate_rows": int(
                    dataframe.duplicated().sum()
                ),
                "column_names": list(dataframe.columns)
            }

            # Find fraud status column
            fraud_col = next(
                (
                    col for col in dataframe.columns
                    if col.lower().strip() in [
                        "is_fraud",
                        "fraud",
                        "fraud_flag"
                    ]
                ),
                None
            )

            # Find transaction amount column
            amount_col = next(
                (
                    col for col in dataframe.columns
                    if col.lower().strip() in [
                        "amt",
                        "amount",
                        "transaction_amount",
                        "transaction amt",
                        "purchase_amount"
                    ]
                ),
                None
            )

            # Find city column
            city_col = next(
                (
                    col for col in dataframe.columns
                    if col.lower().strip() in [
                        "city",
                        "merchant_city",
                        "transaction_city"
                    ]
                ),
                None
            )

            # STEP 28.2: TRANSACTION AMOUNT ANALYSIS
            if amount_col:

                amounts = pd.to_numeric(
                    dataframe[amount_col],
                    errors="coerce"
                ).dropna()

                if not amounts.empty:

                    facts["transaction_amount"] = {
                        "column": amount_col,
                        "count": int(amounts.count()),
                        "mean": round(
                            float(amounts.mean()), 2
                        ),
                        "median": round(
                            float(amounts.median()), 2
                        ),
                        "minimum": round(
                            float(amounts.min()), 2
                        ),
                        "maximum": round(
                            float(amounts.max()), 2
                        ),
                        "total": round(
                            float(amounts.sum()), 2
                        )
                    }

            # STEP 28.3: FRAUD ANALYSIS
            if fraud_col:

                fraud_values = pd.to_numeric(
                    dataframe[fraud_col],
                    errors="coerce"
                )

                fraud_mask = fraud_values == 1
                nonfraud_mask = fraud_values == 0

                fraud_count = int(fraud_mask.sum())
                nonfraud_count = int(nonfraud_mask.sum())

                denominator = int(
                    fraud_values.notna().sum()
                )

                facts["fraud_metrics"] = {
                    "fraud_column": fraud_col,
                    "fraud_transactions": fraud_count,
                    "non_fraud_transactions": nonfraud_count,
                    "valid_status_rows": denominator,
                    "fraud_percentage_of_valid_status_rows": round(
                        fraud_count / denominator * 100,
                        2
                    ) if denominator else 0
                }

                # STEP 28.4: FRAUD AMOUNT COMPARISON
                if amount_col:

                    numeric_amount = pd.to_numeric(
                        dataframe[amount_col],
                        errors="coerce"
                    )

                    fraud_amounts = (
                        numeric_amount[fraud_mask].dropna()
                    )

                    nonfraud_amounts = (
                        numeric_amount[nonfraud_mask].dropna()
                    )

                    facts["fraud_metrics"][
                        "average_fraud_amount"
                    ] = (
                        round(
                            float(fraud_amounts.mean()), 2
                        )
                        if not fraud_amounts.empty
                        else None
                    )

                    facts["fraud_metrics"][
                        "average_non_fraud_amount"
                    ] = (
                        round(
                            float(nonfraud_amounts.mean()), 2
                        )
                        if not nonfraud_amounts.empty
                        else None
                    )

                # STEP 28.5: CITY-WISE FRAUD RATE
                if city_col:

                    city_data = dataframe[
                        [city_col, fraud_col]
                    ].copy()

                    city_data["_fraud_numeric"] = pd.to_numeric(
                        city_data[fraud_col],
                        errors="coerce"
                    )

                    city_data = city_data.dropna(
                        subset=[city_col, "_fraud_numeric"]
                    )

                    city_summary = city_data.groupby(
                        city_col
                    ).agg(
                        transactions=(
                            "_fraud_numeric",
                            "size"
                        ),
                        fraud_transactions=(
                            "_fraud_numeric",
                            lambda s: int((s == 1).sum())
                        )
                    )

                    city_summary["fraud_rate_pct"] = (
                        city_summary["fraud_transactions"]
                        / city_summary["transactions"]
                        * 100
                    ).round(2)

                    # Cities with at least 10 transactions
                    eligible_cities = city_summary[
                        city_summary["transactions"] >= 10
                    ].sort_values(
                        [
                            "fraud_rate_pct",
                            "fraud_transactions"
                        ],
                        ascending=False
                    ).head(10)

                    facts[
                        "city_fraud_summary_min_10_transactions"
                    ] = (
                        eligible_cities.reset_index().to_dict(
                            orient="records"
                        )
                    )

            # STEP 28.6: NUMERIC SUMMARIES
            # Skip likely identifier columns
            numeric_columns = dataframe.select_dtypes(
                include="number"
            ).columns

            numeric_summaries = {}

            for col in numeric_columns:

                col_lower = col.lower()

                if any(
                    token in col_lower
                    for token in [
                        "id",
                        "cc_num",
                        "card",
                        "account",
                        "zip",
                        "postal"
                    ]
                ):
                    continue

                values = pd.to_numeric(
                    dataframe[col],
                    errors="coerce"
                ).dropna()

                if values.empty:
                    continue

                numeric_summaries[col] = {
                    "mean": round(
                        float(values.mean()), 2
                    ),
                    "median": round(
                        float(values.median()), 2
                    ),
                    "min": round(
                        float(values.min()), 2
                    ),
                    "max": round(
                        float(values.max()), 2
                    )
                }

            facts[
                "numeric_summaries_excluding_likely_ids"
            ] = numeric_summaries

            return facts

        # STEP 28.7: GENERATE INSIGHTS BUTTON
        if st.button(
            "✨ Generate AI Business Insights",
            key="generate_business_insights"
        ):

            with st.spinner(
                "Analyzing dataset and generating recommendations..."
            ):

                try:

                    business_facts = build_business_facts(df)

                    # STEP 28.8: AI INSIGHT PROMPT
                    insight_messages = [
                        {
                            "role": "system",
                            "content": """
You are a careful senior data analyst and business advisor.

Analyze the Python-calculated facts provided by the user.

Rules:
1. Do not invent, estimate, or alter numerical values.
2. Do not claim causation from correlation.
3. Mention sample-size limitations when relevant.
4. If a metric or category is absent, say it is unavailable.
5. Write in clear, simple language matching the user's language.
6. Recommendations must be practical and connected to findings.
7. Do not describe ID or card-number columns as meaningful
   statistical distributions.

Output format:

1. Executive Summary
2. Key Data Findings
3. Risk Areas / Patterns
4. Actionable Business Recommendations
5. Limitations / What should be checked next
"""
                        },
                        {
                            "role": "user",
                            "content": (
                                "Create business insights and recommendations "
                                "from these calculated dataset facts:\n"
                                + json.dumps(
                                    business_facts,
                                    indent=2,
                                    default=str
                                )
                            )
                        }
                    ]

                    # STEP 28.9: OLLAMA AI CALL
                    insight_response = ollama.chat(
                        model="llama3.2:3b",
                        messages=insight_messages
                    )

                    insights_text = (
                        insight_response["message"]["content"]
                    )

                    st.markdown("### 📌 Generated Insights")

                    st.markdown(insights_text)

                    st.session_state[
                        "latest_business_insights"
                    ] = insights_text

                except Exception as e:

                    st.error(
                        f"Insights Error: {str(e)}"
                    )

        # STEP 28.10: PRESERVE INSIGHTS AFTER RERUN
        if st.session_state.get(
            "latest_business_insights"
        ):

            with st.expander(
                "View latest generated insights",
                expanded=False
            ):

                st.markdown(
                    st.session_state[
                        "latest_business_insights"
                    ]
                )

        # ----------------------------------
        # STEP 29.1: PDF REPORT DOWNLOAD
        # ----------------------------------
        st.subheader("📄 Download Business Report")
        st.caption("Create a PDF summary of the currently filtered dataset, numeric analysis, data quality, fraud metrics (if available), and latest AI insights.")

        try:
            pdf_report_bytes = create_pdf_report(
                dataframe=df,
                insights_text=st.session_state.get("latest_business_insights", "")
            )

            st.download_button(
                label="⬇️ Download PDF Business Report",
                data=pdf_report_bytes,
                file_name=f"AI_Data_Analyst_Report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf",
                mime="application/pdf",
                key="download_pdf_business_report"
            )
        except Exception as pdf_error:
            st.error(f"PDF Report Error: {str(pdf_error)}")

        # ----------------------------------
        # STEP 29.2: EMAIL PDF BUSINESS REPORT
        # ----------------------------------
        st.subheader("📧 Email Business Report")
        receiver_email = st.text_input(
            "Enter receiver email address",
            placeholder="example@gmail.com",
            key="receiver_email_input"
        )

        if st.button("📨 Send PDF Report via Email", key="send_pdf_email_button"):
            if not receiver_email.strip():
                st.warning("Please enter a receiver email address.")
            elif "@" not in receiver_email or "." not in receiver_email.split("@")[-1]:
                st.warning("Please enter a valid email address.")
            else:
                try:
                    email_pdf_bytes = create_pdf_report(
                        dataframe=df,
                        insights_text=st.session_state.get("latest_business_insights", "")
                    )
                    with st.spinner("Sending report email..."):
                        send_email_report(receiver_email.strip(), email_pdf_bytes)
                    st.success(f"📧 Report sent successfully to {receiver_email.strip()}!")
                except Exception as email_error:
                    st.error(f"Email sending failed: {str(email_error)}")

        # ----------------------------------
        # STEP 26.12: CHAT INTERFACE
        # ----------------------------------

        st.subheader("Chat with your Data")

        if "messages" not in st.session_state:
            st.session_state.messages = []

        for message in st.session_state.messages:

            with st.chat_message(
                message["role"]
            ):

                st.write(
                    message["content"]
                )

        question = st.chat_input(
            "Ask a question about your dataset..."
        )

        # ----------------------------------
        # STEP 26.13: AI AGENT RESPONSE
        # ----------------------------------

        if question:

            st.session_state.messages.append({
                "role": "user",
                "content": question
            })

            with st.chat_message("user"):
                st.write(question)

            with st.chat_message("assistant"):

                # STEP 26.14: SYSTEM PROMPT
                messages = [
                    {
                        "role": "system",
                        "content": f"""
You are an intelligent AI Data Analyst.

Dataset columns:
{list(df.columns)}

Dataset contains {len(df)} rows.

Rules:
1. Use analyze_dataframe for exact calculations.
2. Never guess numerical values.
3. Use exact column names.
4. Explain results clearly and simply.
5. For complete EDA, use automatic_eda.
6. For multiple calculations, call tools as needed.
7. Answer in the language used by the user.
8. Explain fraud percentage as percentage of all rows.
9. Use web_search when the user asks for current/latest information, news, "
   "or facts that are outside the uploaded dataset.
10. For web-search answers, distinguish web information from dataset findings "
    "and include source URLs from the tool results.
"""
                    },
                    {
                        "role": "user",
                        "content": question
                    }
                ]

                # STEP 26.15: TOOL CALLING LOOP
                try:

                    answer = None

                    # Route explicit current/latest/web questions directly to Tavily.
                    # This avoids relying on a small local model to choose the tool.
                    web_triggers = [
                        "latest", "current", "up to date", "up-to-date", "today",
                        "recent", "news", "internet", "online", "web search",
                        "search the web", "latest version", "release date", "released",
                        "this year", "2026", "2025", "2024"
                    ]
                    question_lower = question.lower()
                    force_web_search = any(
                        trigger in question_lower for trigger in web_triggers
                    )

                    if force_web_search:
                        search_results = web_search(question)

                        if isinstance(search_results, str):
                            answer = search_results
                        elif not search_results:
                            answer = "Web search returned no results. Please try a more specific query."
                        else:
                            evidence = json.dumps(search_results, indent=2, ensure_ascii=False)
                            web_messages = [
                                {
                                    "role": "system",
                                    "content": (
                                        "You answer using the web search evidence provided. "
                                        "Do not use your pretrained memory for current facts. "
                                        "If evidence is insufficient or contradictory, say so. "
                                        "Keep the answer concise and include the source URLs exactly "
                                        "as provided in the search results."
                                    )
                                },
                                {
                                    "role": "user",
                                    "content": (
                                        f"Question: {question}\n\n"
                                        f"Tavily web search evidence (JSON):\n{evidence}\n\n"
                                        "Answer the question based on this evidence and cite the URLs."
                                    )
                                }
                            ]
                            web_response = ollama.chat(
                                model="llama3.2:3b",
                                messages=web_messages
                            )
                            answer = web_response["message"]["content"]

                    if answer is None:
                        for step in range(5):

                            response = ollama.chat(
                                model="llama3.2:3b",
                                messages=messages,
                                tools=tools
                            )

                            assistant_message = (
                                response["message"]
                            )

                            # No more tool calls
                            if not assistant_message.get(
                                "tool_calls"
                            ):

                                answer = (
                                    assistant_message["content"]
                                )

                                break

                            # Add assistant tool-call message
                            messages.append(
                                assistant_message
                            )

                            # Execute requested tools
                            for tool_call in (
                                assistant_message["tool_calls"]
                            ):

                                function_name = (
                                    tool_call["function"]["name"]
                                )

                                arguments = (
                                    tool_call["function"]["arguments"]
                                )

                                if function_name == "analyze_dataframe":

                                    result = analyze_dataframe(
                                        df=df,
                                        operation=arguments.get(
                                            "operation"
                                        ),
                                        column=arguments.get(
                                            "column"
                                        ),
                                        value=arguments.get(
                                            "value"
                                        ),
                                        top_n=arguments.get(
                                            "top_n", 10
                                        )
                                    )

                                elif function_name == "web_search":

                                    result = web_search(
                                        query=arguments.get("query", "")
                                    )

                                else:

                                    result = {
                                        "error": "Unknown tool requested."
                                    }

                                # STEP 26.16: SEND TOOL RESULT TO MODEL
                                messages.append({
                                    "role": "tool",
                                    "content": json.dumps(
                                        result,
                                        default=str
                                    )
                                })

                    if answer is None:

                        answer = (
                            "I could not complete the analysis "
                            "within the allowed tool-call steps."
                        )

                    st.write(answer)

                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": answer
                    })

                except Exception as e:

                    st.error(
                        f"Agent Error: {str(e)}"
                    )

    except Exception as e:

        st.error(
            f"Dataset Error: {str(e)}"
        )


else:

    # UNIVERSAL SQL DATABASE CHAT (works without CSV upload)
    st.info("No CSV dataset uploaded. You can still chat with any MySQL database you have permission to access.")
    st.subheader("💬 Universal SQL Database Chat")
    st.caption("Choose a database and table, or select all tables. CSV upload is not required.")

    try:
        available_databases = get_databases()

        if not available_databases:
            st.warning("No accessible MySQL databases found for this account.")
        else:
            selected_database = st.selectbox(
                "Select MySQL database",
                available_databases,
                key="universal_sql_database"
            )

            available_tables = get_tables(selected_database)
            table_choices = ["All tables"] + available_tables

            selected_table = st.selectbox(
                "Select table",
                table_choices,
                key="universal_sql_table"
            )

            if selected_table == "All tables":
                schema_map = {
                    table: get_columns(table, selected_database)
                    for table in available_tables
                }
            else:
                schema_map = {
                    selected_table: get_columns(selected_table,selected_database)
                }

            if not schema_map:
                st.warning("The selected database has no accessible tables.")
            else:
                st.caption("Schema loaded for: " + ", ".join(schema_map.keys()))

                if "universal_sql_chat_messages" not in st.session_state:
                    st.session_state.universal_sql_chat_messages = []

                for sql_message in st.session_state.universal_sql_chat_messages:
                    with st.chat_message(sql_message["role"]):
                        st.write(sql_message["content"])
                        if sql_message.get("sql"):
                            st.code(sql_message["sql"], language="sql")
                        if sql_message.get("result") is not None:
                            st.dataframe(sql_message["result"], width="stretch")

                sql_question = st.chat_input(
                    f"Ask a question about {selected_database}...",
                    key="universal_sql_chat_input"
                )

                if sql_question:
                    st.session_state.universal_sql_chat_messages.append({
                        "role": "user",
                        "content": sql_question
                    })

                    with st.chat_message("user"):
                        st.write(sql_question)

                    with st.chat_message("assistant"):
                        try:
                            # Block destructive SQL requests before generating SQL
                            unsafe_patterns = [
                             r"\b(delete|drop|truncate|alter|insert|update|create|grant|revoke)\b"
                                ]

                            if any(re.search(pattern, sql_question, re.IGNORECASE) for pattern in unsafe_patterns):
                                 raise ValueError(
                                    "Unsafe request blocked. Only read-only SELECT queries are allowed."
                                    )
                            
                            with st.spinner("Generating, validating, and running SQL (up to 3 correction attempts)..."):
                                max_attempts = 3
                                last_error = None
                                cleaned_sql = ""

                                for attempt in range(1, max_attempts + 1):
                                    # Include the prior MySQL error on retries so the model
                                    # can repair syntax/alias/column mistakes.
                                    correction_question = sql_question
                                    if last_error:
                                        correction_question = (
                                            f"Original user request: {sql_question}\\n"
                                            f"Your previous SQL failed in MySQL with this error: {last_error}\\n"
                                            "Correct the query based on the error. Check all aliases, columns, "
                                            "GROUP BY logic, and MySQL 8 syntax. Return only one corrected SELECT query."
                                        )

                                    generated_sql = generate_sql(
                                        question=correction_question,
                                        database_name=selected_database,
                                        schema_map=schema_map
                                    )

                                    cleaned_sql = generated_sql.strip()
                                    cleaned_sql = re.sub(
                                        r"```(?:sql)?", "", cleaned_sql, flags=re.IGNORECASE
                                    ).replace("```", "").strip()
                                    cleaned_sql = cleaned_sql.rstrip(";").strip()
                                    lower_sql = cleaned_sql.lower()
                                    padded_sql = f" {lower_sql} "

                                    forbidden_sql_tokens = [
                                        " insert ", " update ", " delete ", " drop ", " alter ",
                                        " create ", " truncate ", " grant ", " revoke ", " call ",
                                        " execute ", " into outfile ", " into dumpfile ",
                                        " load_file(", " sleep(", " benchmark("
                                    ]

                                    # Keep the safety validation outside the retry-on-SQL-error
                                    # path: unsafe model output is rejected, not auto-repaired/executed.
                                    if not lower_sql.startswith("select ") and not lower_sql.startswith("with "):
                                        raise ValueError("Only read-only SELECT queries are permitted.")
                                    if ";" in cleaned_sql:
                                        raise ValueError("Only one SQL statement is permitted.")
                                    if any(token in padded_sql for token in forbidden_sql_tokens):
                                        raise ValueError("Generated SQL contains a prohibited operation.")

                                    try:
                                        result_df = execute_sql(
                                            query=cleaned_sql,
                                            database_name=selected_database
                                        )
                                        last_error = None
                                        break
                                    except Exception as sql_error:
                                        last_error = str(sql_error)
                                        if attempt == max_attempts:
                                            raise RuntimeError(
                                                f"SQL execution failed after {max_attempts} attempts. "
                                                f"Last MySQL error: {last_error}"
                                            ) from sql_error

                                assistant_text = "SQL query executed successfully."

                            st.write(assistant_text)
                            st.markdown("**Generated SQL**")
                            st.code(cleaned_sql, language="sql")
                            st.markdown("**Query Result**")
                            st.dataframe(result_df, width="stretch")

                            st.session_state.universal_sql_chat_messages.append({
                                "role": "assistant",
                                "content": assistant_text,
                                "sql": cleaned_sql,
                                "result": result_df
                            })

                        except Exception as e:
                            error_text = f"SQL Agent Error: {e}"
                            st.error(error_text)
                            st.session_state.universal_sql_chat_messages.append({
                                "role": "assistant",
                                "content": error_text
                            })

    except Exception as e:
        st.error(f"Could not load MySQL databases: {e}")


# ----------------------------------
# CHAT HISTORY SIDEBAR (render after chat processing)
# ----------------------------------
with st.sidebar:
    st.markdown("## 🕘 Chat History")

    if "messages" in st.session_state and st.session_state.messages:
        st.caption("CSV Data Analyst chat — current Streamlit session")
        for history_index, history_item in enumerate(st.session_state.messages):
            label = f"{history_index + 1}. {history_item['role'].title()}: "
            label += history_item["content"][:70].replace("\\n", " ")
            st.caption(label)

        history_json = json.dumps(
            st.session_state.messages,
            ensure_ascii=False,
            indent=2,
            default=str
        )
        st.download_button(
            "⬇️ Export Data Chat History",
            data=history_json,
            file_name="data_chat_history.json",
            mime="application/json",
            key="export_data_chat_history"
        )

        if st.button("🗑️ Clear Data Chat History", key="clear_data_chat_history"):
            st.session_state.messages = []
            st.rerun()

    elif "universal_sql_chat_messages" in st.session_state and st.session_state.universal_sql_chat_messages:
        st.caption("Universal SQL chat — current session")
        for history_index, history_item in enumerate(st.session_state.universal_sql_chat_messages):
            label = f"{history_index + 1}. {history_item['role'].title()}: "
            label += history_item["content"][:70].replace("\\n", " ")
            st.caption(label)

        exportable_sql_history = []
        for history_item in st.session_state.universal_sql_chat_messages:
            export_item = dict(history_item)
            result_data = export_item.get("result")
            if result_data is not None and hasattr(result_data, "to_dict"):
                export_item["result"] = result_data.to_dict(orient="records")
            exportable_sql_history.append(export_item)

        sql_history_json = json.dumps(
            exportable_sql_history,
            ensure_ascii=False,
            indent=2,
            default=str
        )
        st.download_button(
            "⬇️ Export SQL Chat History",
            data=sql_history_json,
            file_name="sql_chat_history.json",
            mime="application/json",
            key="export_universal_sql_chat_history"
        )

        if st.button("🗑️ Clear SQL Chat History", key="clear_universal_sql_chat_history"):
            st.session_state.universal_sql_chat_messages = []
            st.rerun()

    else:
        st.caption("No chat messages yet.")

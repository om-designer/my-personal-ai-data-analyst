My Personal AI Data Analyst

An AI-powered data analysis and SQL assistant built with **Streamlit, Ollama (Llama 3.2:3B), and MySQL**. It helps users analyze CSV datasets, generate insights, create reports, and interact with MySQL databases using natural language.

 Features

- CSV Data Analysis
- Automated Exploratory Data Analysis (EDA)
- Interactive Dashboard and Data Visualization
- AI-Powered Business Insights using Ollama
- PDF Report Generation
- Email Report Delivery
- Web Search Integration using Tavily
- Natural-Language SQL Assistant
- Automatic SQL Query Generation
- SQL Query Execution and Result Visualization
- SQL Safety Guardrails
- Chat History Export and Clear Functionality

Tech Stack

- Python
- Streamlit
- Ollama (Llama 3.2:3B)
- MySQL
- Pandas
- NumPy
- Matplotlib
- Seaborn
- ReportLab
- Tavily Python SDK
- MySQL Connector/Python

Project Structure

my-personal-ai-data-analyst/
│
├── app.py
├── database.py
├── sql_agent.py
├── requirements.txt
├── README.md
└── .gitignore
```

Prerequisites

- Python 3.10+
- MySQL Server
- Ollama
- Llama 3.2:3B model
- Tavily API Key
- SMTP App Password (for email reports)

 Installation and Setup

 1. Clone the Repository

git clone https://github.com/om-designer/my-personal-ai-data-analyst.git

cd my-personal-ai-data-analyst

2. Create Virtual Environment

python -m venv .venv

Activate it on Windows:

.venv\Scripts\activate

 3. Install Dependencies

pip install -r requirements.txt

Ensure the following package is included in requirements.txt:

mysql-connector-python

 4. Configure Ollama

Pull the required model:

ollama pull llama3.2:3b

Keep Ollama running while using the application.

5. Configure Streamlit Secrets

Create a local file:

`.streamlit/secrets.toml`

Add your credentials:

TAVILY_API_KEY = "your_tavily_api_key"

[mysql]
host = "localhost"
user = "your_mysql_username"
password = "your_mysql_password"
database = "your_database_name"

[email]
sender_email = "your_email@example.com"
app_password = "your_email_app_password"

6. Run the Application
streamlit run app.py

 Security

- SQL guardrails restrict queries to SELECT and WITH statements and reject modifying keywords.
- Use a dedicated MySQL user with read-only permissions.
- Never expose database credentials or API keys.
- Access only databases and datasets you are authorized to use.

 Future Improvements

- Support for additional database engines
- Advanced SQL validation
- More visualization options
- Cloud deployment

## Application Screenshots

### Main Dashboard
![Dashboard](main_dashboard.png)

### AI Insights
![AI Insights](AI_Insights.png)

### Chat With AI Agent
![AI Chat](Chat_With_AI_Agent.png)

### PDF Report
![PDF Report](pdf_report.png)

### Business Report and Email Support
![Business Report](Business_report_Mail_support.png)
 Author
**Om Hiwale**

GitHub: https://github.com/om-designer

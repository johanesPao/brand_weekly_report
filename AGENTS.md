# Weekly Report Generator - Specification

## Overview

Automated weekly report generator that processes Excel files, uses LLM to summarize and highlight key insights, and sends email with the report attached.

## Tech Stack

| Component | Technology |
|-----------|------------|
| Language | Python 3.10+ |
| Excel Processing | pandas + openpyxl |
| LLM | Anthropic Claude (via OpenRouter) |
| Email | Gmail SMTP |
| Scheduling | Cron (Ubuntu VPS) |

## Project Structure

```
brand_weekly_report/
├── AGENTS.md              # This file
├── config.yaml            # All configuration (DB, SMTP, OpenRouter, etc.)
├── requirements.txt       # Dependencies
├── src/
│   ├── main.py            # Entry point, orchestration
│   ├── config.py          # Config loader
│   ├── excel_processor.py # Read/parse Excel files
│   ├── data_summarizer.py # LLM integration & summarization
│   ├── email_sender.py    # Gmail SMTP handling
│   └── utils.py           # Helpers
├── templates/
│   └── prompt_template.txt # LLM prompt structure
└── .env                   # Secrets (API keys, credentials)
```

## Configuration (config.yaml)

```yaml
openrouter:
  api_key: "${OPENROUTER_API_KEY}"
  model: "anthropic/claude-3-haiku"  # or claude-3-sonnet for better quality
  temperature: 0.7
  max_tokens: 2000

email:
  smtp_host: "smtp.gmail.com"
  smtp_port: 587
  username: "${GMAIL_USERNAME}"
  password: "${GMAIL_APP_PASSWORD}"  # Use App Password if 2FA enabled
  from: "sender@example.com"
  to:
    - "team@example.com"
  cc: []
  subject_template: "Weekly Report - Week {week_number}, {year}"

reports:
  current_week_path: "/path/to/current_week_report.xlsx"
  ytd_reports_path: "/path/to/ytd_reports/"  # Directory containing YTD reports
  output_path: "/path/to/output/"  # For generated summaries/logs
```

## Data Flow

```
1. Cron triggers main.py (e.g., every Friday 5pm)

2. excel_processor.py:
   - Load current_week_report.xlsx
   - Load all weekly reports from YTD (Jan → current week)
   - Aggregate metrics, calculate trends

3. data_summarizer.py:
   - Format data into structured prompt
   - Call OpenRouter (Claude) API
   - Get summarized insights + highlights

4. email_sender.py:
   - Compose email with summary body
   - Attach current_week_report.xlsx
   - Send via Gmail SMTP

5. Log success/failure
```

## Key Modules

### 1. excel_processor.py

**Responsibilities:**
- Read Excel files using pandas with chunked reading for large files
- Handle multiple sheets (up to 7)
- Extract and aggregate metrics from YTD reports
- Calculate trends/comparisons vs previous weeks

**Functions:**
- `read_excel_file(filepath: str) -> Dict` - Read single Excel file
- `read_large_sheet(filepath: str, sheet_name: str, chunksize: int)` - Chunked reading for 100K+ rows
- `aggregate_ytd_data(report_dir: str) -> Dict` - Load all YTD reports
- `calculate_trends(current: Dict, ytd: List[Dict]) -> Dict` - Week-over-week comparisons

### 2. data_summarizer.py

**Responsibilities:**
- Build structured prompt for LLM
- Call OpenRouter API with Anthropic Claude
- Parse and return email body

**Functions:**
- `build_prompt(current_data: Dict, ytd_trends: Dict) -> str` - Create prompt from data
- `call_llm(prompt: str) -> str` - Call OpenRouter API
- `parse_summary(response: str) -> str` - Clean and format LLM response

**Prompt Strategy:**
- Include current week highlights (top metrics, changes vs last week)
- Include YTD trends (cumulative numbers, patterns)
- Specific questions: "What are 3 key takeaways?", "Any anomalies?"
- Instruction: "Write in professional business English"

### 3. email_sender.py

**Responsibilities:**
- Compose email with subject, body, and attachment
- Send via Gmail SMTP

**Functions:**
- `compose_email(subject: str, body: str, attachment_path: str) -> MIMEMultipart`
- `send_email(message: MIMEMultipart) -> bool`

### 4. config.py

**Responsibilities:**
- Load configuration from config.yaml
- Handle environment variable substitution
- Provide typed config access

### 5. main.py

**Responsibilities:**
- Orchestrate the entire flow
- Handle errors and logging
- Exit with appropriate status code

**Flow:**
```
1. Load configuration
2. Read current week report
3. Read YTD reports and calculate trends
4. Build prompt and call LLM
5. Compose and send email
6. Log results
```

## Deployment

### Ubuntu VPS Setup

```bash
# Create virtual environment
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Test run
python src/main.py

# Add cron job (every Friday at 5pm)
crontab -e
# 0 17 * * 5 /home/user/brand_weekly_report/venv/bin/python /home/user/brand_weekly_report/src/main.py >> /home/user/brand_weekly_report/logs/cron.log 2>&1
```

## Requirements (requirements.txt)

```
pandas>=2.0.0
openpyxl>=3.1.0
pyyaml>=6.0
requests>=2.28.0
python-dotenv>=1.0.0
```

## Environment Variables (.env)

```
OPENROUTER_API_KEY=your_openrouter_api_key
GMAIL_USERNAME=your_email@gmail.com
GMAIL_APP_PASSWORD=your_gmail_app_password
```

## Gmail SMTP Setup

1. Enable 2-Factor Authentication on Gmail
2. Generate an App Password: https://support.google.com/accounts/answer/185833
3. Use the App Password in `.env` (not your regular password)

## Future Considerations

- [ ] Support for Microsoft 365 / Outlook via Graph API
- [ ] Alternative LLM providers (OpenAI GPT-4, Meta Llama)
- [ ] Database storage for report history
- [ ] Web dashboard for viewing historical reports
- [ ] Support for other email providers

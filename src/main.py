import sys
import logging
from datetime import datetime

from config import get_config
from excel_processor import (
    read_excel_file,
    aggregate_ytd_data,
    calculate_trends,
    format_data_for_prompt,
)
from data_summarizer import build_prompt, call_llm, parse_summary
from email_sender import compose_email, send_email
from utils import setup_logging, get_week_number, get_current_year


def main():
    config = get_config()

    reports_config = config.reports
    output_path = reports_config.get("output_path", "./output")
    logger = setup_logging(output_path)

    logger.info("=" * 50)
    logger.info("Starting Weekly Report Generation")
    logger.info("=" * 50)

    try:
        current_week_path = reports_config.get("current_week_path")
        ytd_reports_path = reports_config.get("ytd_reports_path")

        logger.info(f"Reading current week report: {current_week_path}")
        current_data = read_excel_file(current_week_path)
        current_data["filename"] = "current_week_report.xlsx"

        logger.info(f"Reading YTD reports from: {ytd_reports_path}")
        ytd_reports = aggregate_ytd_data(ytd_reports_path)

        trends = calculate_trends(current_data, ytd_reports)
        logger.info(f"Calculated trends: {trends.get('trend', 'Trends calculated')}")

        logger.info("Formatting data for LLM prompt")
        current_week_formatted = format_data_for_prompt(
            current_data, trends, ytd_reports
        )
        ytd_formatted = (
            f"Week-over-week comparison: {trends.get('sheet_comparisons', {})}"
        )
        if ytd_reports:
            ytd_formatted += f"\nTotal YTD reports processed: {len(ytd_reports)}"

        prompt = build_prompt(current_week_formatted, ytd_formatted)
        logger.info("Calling LLM to generate summary")

        summary = call_llm(prompt, config.openrouter)
        email_body = parse_summary(summary)

        logger.info("Composing email")
        week_number = get_week_number()
        year = get_current_year()

        email_config = config.email
        subject_template = email_config.get(
            "subject_template", "Weekly Report - Week {week_number}, {year}"
        )
        subject = subject_template.format(week_number=week_number, year=year)

        message = compose_email(
            subject=subject,
            body=email_body,
            from_email=email_config.get("from", email_config.get("username")),
            to_recipients=email_config.get("to", []),
            cc_recipients=email_config.get("cc", []),
            attachment_path=current_week_path,
        )

        logger.info("Sending email")
        send_email(message, email_config)

        logger.info("=" * 50)
        logger.info("Weekly Report Generation Completed Successfully")
        logger.info("=" * 50)
        return 0

    except FileNotFoundError as e:
        logger.error(f"File not found: {e}")
        return 1
    except ValueError as e:
        logger.error(f"Configuration error: {e}")
        return 1
    except Exception as e:
        logger.error(f"Unexpected error: {e}", exc_info=True)
        return 1


if __name__ == "__main__":
    sys.exit(main())

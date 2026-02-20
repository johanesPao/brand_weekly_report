import pandas as pd
import logging
from pathlib import Path
from typing import Dict, List, Optional


logger = logging.getLogger(__name__)


def read_excel_file(filepath: str, chunksize: Optional[int] = None) -> Dict:
    file_path = Path(filepath)
    if not file_path.exists():
        raise FileNotFoundError(f"File not found: {filepath}")

    result = {"filepath": str(file_path), "sheets": {}}

    excel_file = pd.ExcelFile(file_path)
    for sheet_name in excel_file.sheet_names:
        if chunksize and chunksize > 0:
            chunks = []
            for chunk in pd.read_excel(
                file_path, sheet_name=sheet_name, chunksize=chunksize
            ):
                chunks.append(chunk)
            result["sheets"][sheet_name] = pd.concat(chunks, ignore_index=True)
        else:
            result["sheets"][sheet_name] = pd.read_excel(
                file_path, sheet_name=sheet_name
            )

    logger.info(f"Read file: {filepath}, sheets: {list(result['sheets'].keys())}")
    return result


def read_large_sheet(filepath: str, sheet_name: str, chunksize: int = 10000):
    for chunk in pd.read_excel(filepath, sheet_name=sheet_name, chunksize=chunksize):
        yield chunk


def extract_sheet_summary(df: pd.DataFrame) -> Dict:
    if df.empty:
        return {
            "row_count": 0,
            "column_count": 0,
            "numeric_columns": {},
            "categorical_columns": {},
        }

    numeric_cols = df.select_dtypes(include=["number"]).columns.tolist()
    categorical_cols = df.select_dtypes(include=["object", "category"]).columns.tolist()

    summary = {
        "row_count": len(df),
        "column_count": len(df.columns),
        "columns": df.columns.tolist(),
        "numeric_columns": {},
        "categorical_columns": {},
    }

    for col in numeric_cols:
        summary["numeric_columns"][col] = {
            "sum": float(df[col].sum()) if not df[col].isna().all() else None,
            "mean": float(df[col].mean()) if not df[col].isna().all() else None,
            "min": float(df[col].min()) if not df[col].isna().all() else None,
            "max": float(df[col].max()) if not df[col].isna().all() else None,
        }

    for col in categorical_cols:
        summary["categorical_columns"][col] = {
            "unique_count": int(df[col].nunique()),
            "top_values": df[col].value_counts().head(5).to_dict(),
        }

    return summary


def aggregate_ytd_data(report_dir: str) -> List[Dict]:
    dir_path = Path(report_dir)
    if not dir_path.exists():
        logger.warning(f"YTD reports directory not found: {report_dir}")
        return []

    excel_files = sorted(dir_path.glob("*.xlsx")) + sorted(dir_path.glob("*.xls"))
    ytd_reports = []

    for file_path in excel_files:
        try:
            report_data = read_excel_file(str(file_path))
            report_summary = {
                "filepath": str(file_path),
                "filename": file_path.name,
                "sheets": {},
            }

            for sheet_name, df in report_data["sheets"].items():
                report_summary["sheets"][sheet_name] = extract_sheet_summary(df)

            ytd_reports.append(report_summary)
            logger.info(f"Processed YTD report: {file_path.name}")
        except Exception as e:
            logger.error(f"Error processing {file_path.name}: {e}")

    return ytd_reports


def calculate_trends(current: Dict, ytd: List[Dict]) -> Dict:
    if not ytd:
        return {"trend": "No previous data available for comparison"}

    last_week = ytd[-1] if ytd else None
    if not last_week:
        return {"trend": "Unable to calculate trends"}

    trends = {
        "current_week": current.get("filename", "current"),
        "previous_week": last_week.get("filename", "unknown"),
        "sheet_comparisons": {},
    }

    current_sheets = current.get("sheets", {})
    previous_sheets = last_week.get("sheets", {})

    for sheet_name in current_sheets.keys():
        if sheet_name in previous_sheets:
            current_rows = current_sheets[sheet_name].get("row_count", 0)
            previous_rows = previous_sheets[sheet_name].get("row_count", 0)

            trends["sheet_comparisons"][sheet_name] = {
                "row_count_change": current_rows - previous_rows,
                "row_count_change_pct": (
                    (current_rows - previous_rows) / previous_rows * 100
                )
                if previous_rows > 0
                else 0,
            }

    return trends


def format_data_for_prompt(
    current_data: Dict, ytd_trends: Dict, ytd_reports: List[Dict]
) -> str:
    prompt_data = []

    prompt_data.append("## CURRENT WEEK DATA")
    prompt_data.append(
        f"File: {current_data.get('filename', 'current_week_report.xlsx')}"
    )
    prompt_data.append("")

    for sheet_name, summary in current_data.get("sheets", {}).items():
        prompt_data.append(f"### Sheet: {sheet_name}")
        prompt_data.append(f"- Rows: {summary.get('row_count', 0)}")
        prompt_data.append(f"- Columns: {summary.get('column_count', 0)}")

        if summary.get("numeric_columns"):
            prompt_data.append("Key Metrics:")
            for col, stats in summary["numeric_columns"].items():
                if stats.get("sum") is not None:
                    prompt_data.append(
                        f"  - {col}: Sum={stats['sum']:.2f}, Avg={stats['mean']:.2f}, Min={stats['min']:.2f}, Max={stats['max']:.2f}"
                    )
        prompt_data.append("")

    if ytd_trends and ytd_trends.get("sheet_comparisons"):
        prompt_data.append("## WEEK-OVER-WEEK TRENDS")
        for sheet_name, comparison in ytd_trends["sheet_comparisons"].items():
            change = comparison.get("row_count_change", 0)
            pct = comparison.get("row_count_change_pct", 0)
            direction = (
                "increased"
                if change > 0
                else "decreased"
                if change < 0
                else "no change"
            )
            prompt_data.append(
                f"- {sheet_name}: {direction} by {abs(change)} rows ({pct:.1f}%)"
            )
        prompt_data.append("")

    if ytd_reports:
        total_rows_by_sheet = {}
        for report in ytd_reports:
            for sheet_name, summary in report.get("sheets", {}).items():
                if sheet_name not in total_rows_by_sheet:
                    total_rows_by_sheet[sheet_name] = 0
                total_rows_by_sheet[sheet_name] += summary.get("row_count", 0)

        if total_rows_by_sheet:
            prompt_data.append("## YTD CUMULATIVE DATA")
            for sheet_name, total_rows in total_rows_by_sheet.items():
                prompt_data.append(
                    f"- {sheet_name}: {total_rows} total rows across {len(ytd_reports)} reports"
                )
            prompt_data.append("")

    return "\n".join(prompt_data)

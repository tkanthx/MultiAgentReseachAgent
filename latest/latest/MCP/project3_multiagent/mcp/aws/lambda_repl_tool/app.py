import os
import re
import io
import uuid
import mimetypes
import logging
import contextlib
from datetime import datetime, timezone
from typing import Optional, Tuple

import boto3
from botocore.exceptions import BotoCoreError, ClientError


logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

# Initialize AWS clients
ssm_client = boto3.client("ssm", region_name="us-east-1")
s3 = boto3.client("s3")

# -------------------------------------------------------------------------
# Fetch SSM parameters
# -------------------------------------------------------------------------
try:
    repl_s3_tool_path = ssm_client.get_parameter(
        Name="/mcp/repl_s3_tool_path", WithDecryption=True
    )["Parameter"]["Value"]
    logger.debug("repl_s3_tool_path set")
except Exception as e:
    logger.error("Failed to fetch repl_s3_tool_path: %s", e)
    raise ValueError(f"Failed to fetch repl_s3_tool_path from SSM: {e}")

try:
    repl_s3_tool_bucket = ssm_client.get_parameter(
        Name="/mcp/repl_s3_tool_bucket", WithDecryption=True
    )["Parameter"]["Value"]
    logger.debug("repl_s3_tool_bucket set")
except Exception as e:
    logger.error("Failed to fetch repl_s3_tool_bucket: %s", e)
    raise ValueError(f"Failed to fetch repl_s3_tool_bucket from SSM: {e}")

# -------------------------------------------------------------------------
# Helper: Extract chart path and notes
# -------------------------------------------------------------------------
def _extract_chart_info(stdout: str) -> Tuple[Optional[str], Optional[str]]:
    path_match = re.search(r"^\s*CHART_PATH:\s*(.+?)\s*$", stdout, re.MULTILINE)
    notes_match = re.search(r"^\s*CHART_NOTES:\s*(.+?)\s*$", stdout, re.MULTILINE)
    chart_path = path_match.group(1).strip() if path_match else None
    chart_notes = notes_match.group(1).strip() if notes_match else None
    return chart_path, chart_notes


# -------------------------------------------------------------------------
# Helper: Upload to S3
# -------------------------------------------------------------------------
def _upload_to_s3(
    file_path: str,
    bucket: Optional[str] = None,
    prefix: Optional[str] = None,
    presign_expires: int = 3600,
) -> Tuple[str, Optional[str]]:
    if not bucket:
        bucket = os.getenv("S3_BUCKET")
    if not bucket:
        raise ValueError("S3 bucket not provided and S3_BUCKET env var is not set.")

    if prefix is None:
        prefix = os.getenv("S3_PREFIX", "charts/")

    # Key format: charts/YYYY/MM/DD/<uuid>.<ext>
    ext = os.path.splitext(file_path)[1].lstrip(".") or "png"
    today = datetime.now(timezone.utc)
    key = f"{prefix.rstrip('/')}/{today:%Y/%m/%d}/{uuid.uuid4()}.{ext}"

    content_type = mimetypes.guess_type(file_path)[0] or "application/octet-stream"

    s3.upload_file(
        Filename=file_path,
        Bucket=bucket,
        Key=key,
        ExtraArgs={"ContentType": content_type},
    )

    s3_uri = f"s3://{bucket}/{key}"

    presigned_url = None
    try:
        presigned_url = s3.generate_presigned_url(
            ClientMethod="get_object",
            Params={"Bucket": bucket, "Key": key},
            ExpiresIn=presign_expires,
        )
    except (BotoCoreError, ClientError):
        logger.warning("Could not generate presigned URL for %s", s3_uri, exc_info=True)

    return s3_uri, presigned_url


# -------------------------------------------------------------------------
# Safe REPL Execution (no multiprocessing)
# -------------------------------------------------------------------------
def safe_exec_repl(code: str) -> str:
    """
    Executes Python code safely (no multiprocessing).
    Captures stdout, supports matplotlib/Agg backend.
    """
    os.environ["MPLBACKEND"] = "Agg"
    stdout_buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(stdout_buf):
            sandbox_globals = {"__name__": "__main__"}
            exec(code, sandbox_globals)
    except Exception as e:
        logger.exception("Execution failed in safe REPL")
        raise RuntimeError(f"Code execution failed: {e}")
    finally:
        output = stdout_buf.getvalue()
        stdout_buf.close()
    return output


# -------------------------------------------------------------------------
# Main tool logic
# -------------------------------------------------------------------------
def python_repl_tool(
    code: str,
    s3_bucket: Optional[str] = None,
    s3_prefix: Optional[str] = None,
    presign_expires: int = 3600,
):
    logger.debug("Executing Python code in Lambda-safe mode.")
    try:
        result = safe_exec_repl(code)
    except Exception as e:
        logger.error("Execution failed: %s", e, exc_info=True)
        return f"Failed to execute. Error: {repr(e)}"

    # Try to find CHART_PATH and CHART_NOTES in stdout
    chart_path, chart_notes = _extract_chart_info(result)
    upload_block = ""

    if chart_path:
        try:
            if not os.path.exists(chart_path):
                raise FileNotFoundError(f"Chart file not found: {chart_path}")

            s3_uri, presigned_url = _upload_to_s3(
                chart_path, bucket=s3_bucket, prefix=s3_prefix, presign_expires=presign_expires
            )

            upload_block = (
                "\n\nUploaded chart to S3:\n"
                f"- S3 URI: `{s3_uri}`\n"
                + (f"- Presigned URL (temporary): {presigned_url}\n" if presigned_url else "")
                + (f"- Notes: {chart_notes}\n" if chart_notes else "")
            )

            # Optional cleanup to free /tmp space in Lambda
            try:
                os.remove(chart_path)
                logger.info("Deleted local chart file after upload: %s", chart_path)
            except Exception as cleanup_err:
                logger.warning("Failed to delete local chart file: %s", cleanup_err)

        except (BotoCoreError, ClientError, ValueError, FileNotFoundError) as e:
            logger.error("S3 upload failed: %s", e, exc_info=True)
            upload_block = f"\n\n⚠️ S3 upload failed: {repr(e)}"

    result_str = (
        "Successfully executed:\n```python\n"
        f"{code}\n```\nStdout:\n"
        f"{result}"
        f"{upload_block}"
    )
    final_response = result_str + "\n\nIf you have completed all tasks, respond with FINAL ANSWER."
    return final_response


# -------------------------------------------------------------------------
# Lambda Handler
# -------------------------------------------------------------------------
def handler(event, context):
    try:
        input_code = event["code"]
        result = python_repl_tool(
            input_code, repl_s3_tool_bucket, repl_s3_tool_path
        )
        return {"statusCode": 200, "body": result}
    except Exception as e:
        logger.exception("python-repl-tool failed")
        return {"statusCode": 500, "error": str(e)}
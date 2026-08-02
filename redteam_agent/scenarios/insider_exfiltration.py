import json
import logging
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone

logger = logging.getLogger("redteam_agent.insider")

ES_URL = "http://elasticsearch:9200"
INDEX_NAME = "logs"


def inject():
    """
    Injects a sequence of logs simulating an insider exfiltration attack:
    1. Unusual data access (many sensitive files read on shared drive).
    2. Data staged (compressed into archive).
    3. Data exfiltrated (large transfer to external IP).
    """
    logger.info("Injecting insider_exfiltration scenario...")

    now = datetime.now(timezone.utc)

    events = [
        {
            "timestamp": (now - timedelta(minutes=15)).isoformat(),
            "event_type": "file",
            "action": "file_read",
            "user": "asmith",
            "file_path": "\\\\corp-share\\finance\\Q3_results.xlsx",
            "bytes_read": 5000000,
        },
        {
            "timestamp": (now - timedelta(minutes=14)).isoformat(),
            "event_type": "file",
            "action": "file_read",
            "user": "asmith",
            "file_path": "\\\\corp-share\\hr\\employee_salaries.pdf",
            "bytes_read": 12000000,
        },
        {
            "timestamp": (now - timedelta(minutes=10)).isoformat(),
            "event_type": "process",
            "action": "process_started",
            "user": "asmith",
            "process_name": "7z.exe",
            "command_line": (
                "7z.exe a C:\\Users\\asmith\\Documents\\backup.zip "
                "\\\\corp-share\\*"
            ),
        },
        {
            "timestamp": (now - timedelta(minutes=5)).isoformat(),
            "event_type": "network",
            "action": "connection",
            "user": "asmith",
            "src_ip": "10.0.0.12",
            "dest_ip": "203.0.113.50",
            "dest_port": 443,
            "bytes_sent": 150000000,
            "protocol": "https",
        },
    ]

    bulk_data = []
    for event in events:
        bulk_data.append(json.dumps({"index": {"_index": INDEX_NAME}}))
        bulk_data.append(json.dumps(event))

    bulk_body = "\n".join(bulk_data) + "\n"

    try:
        req = urllib.request.Request(
            f"{ES_URL}/_bulk", data=bulk_body.encode("utf-8"), method="POST"
        )
        req.add_header("Content-Type", "application/json")
        with urllib.request.urlopen(req) as response:
            if response.status in (200, 201):
                logger.info("Successfully injected insider_exfiltration scenario logs.")
                return True
            else:
                logger.error(
                    f"Failed to inject insider scenario. Status: {response.status}"
                )
                return False
    except Exception as e:
        logger.error(f"Error injecting insider scenario: {e}")
        return False

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    inject()

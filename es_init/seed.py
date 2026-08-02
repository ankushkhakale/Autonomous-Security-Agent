import json
import logging
import sys
import time
import urllib.error
import urllib.request

logging.basicConfig(level=logging.INFO, stream=sys.stdout)
logger = logging.getLogger("es_init")

ES_URL = "http://elasticsearch:9200"
INDEX_NAME = "logs"


def wait_for_es():
    retries = 30
    for _ in range(retries):
        try:
            req = urllib.request.Request(f"{ES_URL}/_cluster/health")
            with urllib.request.urlopen(req) as response:
                if response.status == 200:
                    logger.info("Elasticsearch is ready.")
                    return True
        except Exception:
            pass
        logger.info("Waiting for Elasticsearch...")
        time.sleep(2)
    logger.error("Elasticsearch did not become ready in time.")
    return False


def seed_data():
    # Create index if not exists
    try:
        req = urllib.request.Request(f"{ES_URL}/{INDEX_NAME}", method="PUT")
        req.add_header("Content-Type", "application/json")
        with urllib.request.urlopen(req) as _:
            logger.info(f"Index {INDEX_NAME} created.")
    except urllib.error.HTTPError as e:
        if e.code == 400:
            logger.info(f"Index {INDEX_NAME} already exists.")
        else:
            logger.error(f"Failed to create index: {e}")

    # Bulk data
    bulk_data = []
    events = [
        {
            "timestamp": "2023-10-27T10:00:00Z",
            "event_type": "auth",
            "action": "login_failed",
            "user": "admin",
            "src_ip": "10.0.0.5",
        },
        {
            "timestamp": "2023-10-27T10:00:05Z",
            "event_type": "auth",
            "action": "login_failed",
            "user": "admin",
            "src_ip": "10.0.0.5",
        },
        {
            "timestamp": "2023-10-27T10:00:10Z",
            "event_type": "auth",
            "action": "login_failed",
            "user": "admin",
            "src_ip": "10.0.0.5",
        },
        {
            "timestamp": "2023-10-27T10:05:00Z",
            "event_type": "auth",
            "action": "login_success",
            "user": "admin",
            "src_ip": "10.0.0.5",
        },
        {
            "timestamp": "2023-10-27T10:10:00Z",
            "event_type": "process",
            "action": "sudo",
            "user": "admin",
            "command": "sudo su",
        },
        {
            "timestamp": "2023-10-27T10:15:00Z",
            "event_type": "network",
            "action": "connection",
            "user": "admin",
            "src_ip": "10.0.0.5",
            "dest_ip": "10.0.0.10",
            "port": 22,
        },
    ]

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
                logger.info("Successfully seeded Elasticsearch.")
            else:
                logger.error(f"Failed to seed data. Status: {response.status}")
    except Exception as e:
        logger.error(f"Error seeding data: {e}")


if __name__ == "__main__":
    if wait_for_es():
        seed_data()

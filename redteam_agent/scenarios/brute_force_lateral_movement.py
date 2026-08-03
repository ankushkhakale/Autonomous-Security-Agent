"""
Brute Force → Auth Success → Privilege Escalation → Lateral Movement
Scenario Injector

Injects a realistic log sequence for the brute_force_lateral_movement attack graph.
"""
import json
import logging
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone

logger = logging.getLogger("redteam_agent.brute_force")

ES_URL = "http://elasticsearch:9200"
INDEX_NAME = "logs"


def inject():
    """
    Injects a realistic multi-stage brute-force → lateral movement log sequence:
    1. Repeated failed SSH login attempts on 'admin' account.
    2. One successful auth event for the same account.
    3. sudo/elevation event after auth success.
    4. Outbound SSH connection to a second internal host.
    """
    logger.info("Injecting brute_force_lateral_movement scenario...")

    now = datetime.now(timezone.utc)

    events = []

    # Stage 1: Brute force — 20 repeated failed login attempts
    for i in range(20):
        events.append({
            "timestamp": (now - timedelta(minutes=30, seconds=i * 30)).isoformat(),
            "event_type": "auth",
            "action": "login_failed",
            "user": "admin",
            "src_ip": "192.168.1.55",
            "dest_ip": "10.0.0.5",
            "dest_port": 22,
            "protocol": "ssh",
            "failure_reason": "invalid_password",
        })

    # Stage 2: Auth success — same account, shortly after the failed cluster
    events.append({
        "timestamp": (now - timedelta(minutes=20)).isoformat(),
        "event_type": "auth",
        "action": "login_success",
        "user": "admin",
        "src_ip": "192.168.1.55",
        "dest_ip": "10.0.0.5",
        "dest_port": 22,
        "protocol": "ssh",
    })

    # Stage 3: Privilege escalation — sudo event after auth success
    events.append({
        "timestamp": (now - timedelta(minutes=18)).isoformat(),
        "event_type": "process",
        "action": "process_started",
        "user": "admin",
        "src_ip": "10.0.0.5",
        "process_name": "sudo",
        "command_line": "sudo su -",
        "elevated": True,
    })
    events.append({
        "timestamp": (now - timedelta(minutes=17)).isoformat(),
        "event_type": "auth",
        "action": "privilege_escalated",
        "user": "admin",
        "src_ip": "10.0.0.5",
        "target_user": "root",
        "method": "sudo",
    })

    # Stage 4: Lateral movement — SSH to a second host using same account
    events.append({
        "timestamp": (now - timedelta(minutes=10)).isoformat(),
        "event_type": "network",
        "action": "connection",
        "user": "admin",
        "src_ip": "10.0.0.5",
        "dest_ip": "10.0.0.22",
        "dest_port": 22,
        "protocol": "ssh",
        "bytes_sent": 45000,
    })
    events.append({
        "timestamp": (now - timedelta(minutes=9)).isoformat(),
        "event_type": "auth",
        "action": "login_success",
        "user": "admin",
        "src_ip": "10.0.0.5",
        "dest_ip": "10.0.0.22",
        "dest_port": 22,
        "protocol": "ssh",
    })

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
                logger.info(
                    f"Successfully injected {len(events)} brute_force_lateral_movement logs."
                )
                return True
            else:
                logger.error(f"Failed to inject. Status: {response.status}")
                return False
    except Exception as e:
        logger.error(f"Error injecting brute_force_lateral_movement scenario: {e}")
        return False


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    inject()

import httpx


def send_slack_message(
    *,
    webhook_url: str,
    title: str,
    summary: str,
    run_id: str | None = None,
    client: httpx.Client | None = None,
) -> dict[str, object]:
    url = webhook_url.strip()
    if not url:
        return {
            "configured": False,
            "status": "not_configured",
            "detail": "SLACK_WEBHOOK_URL is not configured in backend/.env.",
        }

    prefix = f"[{run_id}] " if run_id else ""
    payload = {"text": f"*NEXORA OPS* {prefix}{title}\n{summary}"}

    if client is not None:
        resp = client.post(url, json=payload, timeout=8.0)
        resp.raise_for_status()
        return {"configured": True, "status": "sent", "http_status": resp.status_code}

    with httpx.Client(timeout=8.0) as http_client:
        resp = http_client.post(url, json=payload)
        resp.raise_for_status()
        return {"configured": True, "status": "sent", "http_status": resp.status_code}

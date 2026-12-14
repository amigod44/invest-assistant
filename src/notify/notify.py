"""Send a message to the personal channel. All channels are fail-soft and secrets come from env vars."""
import os
import smtplib
import sys
from email.message import EmailMessage

import requests


def send(text, channel="stdout", subject="Invest assistant"):
    if channel == "slack":
        url = os.environ.get("INVEST_SLACK_WEBHOOK")
        if not url:
            print("[notify] INVEST_SLACK_WEBHOOK not set; printing instead", file=sys.stderr)
            print(text)
            return False
        try:
            requests.post(url, json={"text": text}, timeout=10).raise_for_status()
            return True
        except Exception as e:
            print(f"[notify] slack failed: {e}", file=sys.stderr)
            print(text)
            return False
    if channel == "email":
        host, user = os.environ.get("INVEST_SMTP_HOST"), os.environ.get("INVEST_SMTP_USER")
        pw, to = os.environ.get("INVEST_SMTP_PASS"), os.environ.get("INVEST_EMAIL_TO")
        if not all([host, user, pw, to]):
            print("[notify] email env vars missing; printing instead", file=sys.stderr)
            print(text)
            return False
        try:
            m = EmailMessage()
            m["Subject"], m["From"], m["To"] = subject, user, to
            m.set_content(text)
            with smtplib.SMTP_SSL(host, 465, timeout=15) as s:
                s.login(user, pw)
                s.send_message(m)
            return True
        except Exception as e:
            print(f"[notify] email failed: {e}", file=sys.stderr)
            print(text)
            return False
    print(text)
    return True

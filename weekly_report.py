#!/usr/bin/env python3
"""
Cargo Consol — Weekly Email Campaign Report
Sends every Monday 9AM to nagaraj@cargoconsol.in
"""

import urllib.request
import urllib.parse
import json
import os
from datetime import datetime, timezone, timedelta

TRACKER_URL   = os.environ.get("TRACKER_URL", "https://cargoconsol-tracker.onrender.com")
TENANT_ID     = "7db5caa7-9b5c-40ab-a6f8-f95d8202aa3e"
CLIENT_ID     = "2ae3f960-0f3d-4ade-971a-b5708062aad4"
CLIENT_SECRET = "EWh8Q~7cxKtYlZDUwgETFLKgHX5MYz2qON25baF1"
SENDER        = "complaints@cargoconsol.in"
REPORT_TO     = "nagaraj@cargoconsol.in"

def http_post(url, data):
    body = urllib.parse.urlencode(data).encode()
    req  = urllib.request.Request(url, data=body, method="POST")
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode())

def http_get(url, token=None):
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode())

def get_token():
    url  = f"https://login.microsoftonline.com/{TENANT_ID}/oauth2/v2.0/token"
    data = {"grant_type":"client_credentials","client_id":CLIENT_ID,
            "client_secret":CLIENT_SECRET,"scope":"https://graph.microsoft.com/.default"}
    return http_post(url, data)["access_token"]

def send_report(token, subject, html_body):
    encoded = urllib.parse.quote(SENDER, safe="")
    url     = f"https://graph.microsoft.com/v1.0/users/{encoded}/sendMail"
    payload = {"message":{"subject":subject,"body":{"contentType":"HTML","content":html_body},
               "toRecipients":[{"emailAddress":{"address":REPORT_TO}}]},"saveToSentItems":"false"}
    data = json.dumps(payload).encode("utf-8")
    req  = urllib.request.Request(url, data=data, method="POST",
           headers={"Authorization":f"Bearer {token}","Content-Type":"application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return True

def build_report_html(campaigns):
    now_ist = (datetime.now(timezone.utc) + timedelta(hours=5,minutes=30)).strftime("%d %b %Y")

    campaign_rows = ""
    for c in campaigns:
        rate_color = "#27ae60" if c["open_rate"] >= 30 else ("#f39c12" if c["open_rate"] >= 15 else "#e74c3c")
        campaign_rows += f"""
        <tr>
          <td style="padding:10px 12px;border-bottom:1px solid #eee;font-size:13px;font-weight:600">{c.get('campaign_name','—')}</td>
          <td style="padding:10px 12px;border-bottom:1px solid #eee;font-size:12px;color:#666">{c.get('subject','—')[:50]}</td>
          <td style="padding:10px 12px;border-bottom:1px solid #eee;font-size:12px">{c.get('sent_at','')[:10]}</td>
          <td style="padding:10px 12px;border-bottom:1px solid #eee;text-align:center;font-size:14px;font-weight:700;color:#1565c0">{c['total_sent']}</td>
          <td style="padding:10px 12px;border-bottom:1px solid #eee;text-align:center;font-size:14px;font-weight:700;color:#27ae60">{c['total_opened']}</td>
          <td style="padding:10px 12px;border-bottom:1px solid #eee;text-align:center">
            <span style="background:#f0f0f0;color:{rate_color};padding:4px 12px;border-radius:10px;font-size:13px;font-weight:700">{c['open_rate']}%</span>
          </td>
        </tr>"""

    # Detail per campaign
    detail_sections = ""
    for c in campaigns:
        opened_rows = ""
        for o in c.get("opened", [])[:50]:
            opened_rows += f"""
            <tr>
              <td style="padding:6px 10px;border-bottom:1px solid #e8f5e9;font-size:12px">{o['email']}</td>
              <td style="padding:6px 10px;border-bottom:1px solid #e8f5e9;font-size:12px;color:#666">{o['name']}</td>
              <td style="padding:6px 10px;border-bottom:1px solid #e8f5e9;font-size:12px">{o['first_open'][:16]}</td>
              <td style="padding:6px 10px;border-bottom:1px solid #e8f5e9;text-align:center;font-size:12px;color:#1565c0;font-weight:700">{o['open_count']}x</td>
            </tr>"""

        not_opened_list = ", ".join([n["email"] for n in c.get("not_opened", [])[:20]])
        if len(c.get("not_opened", [])) > 20:
            not_opened_list += f" ... and {len(c['not_opened'])-20} more"

        detail_sections += f"""
        <div style="background:#fff;border-radius:12px;padding:20px;box-shadow:0 2px 8px rgba(0,0,0,.06);margin-bottom:20px">
          <h3 style="margin:0 0 4px 0;font-size:15px;color:#0a2342">{c.get('campaign_name','Campaign')}</h3>
          <div style="font-size:12px;color:#888;margin-bottom:14px">Subject: {c.get('subject','')}</div>
          <div style="display:grid;grid-template-columns:repeat(3,1fr);gap:10px;margin-bottom:16px">
            <div style="background:#e8f0fe;border-radius:8px;padding:12px;text-align:center">
              <div style="font-size:22px;font-weight:800;color:#1565c0">{c['total_sent']}</div>
              <div style="font-size:11px;color:#666">Sent</div>
            </div>
            <div style="background:#e8f5e9;border-radius:8px;padding:12px;text-align:center">
              <div style="font-size:22px;font-weight:800;color:#27ae60">{c['total_opened']}</div>
              <div style="font-size:11px;color:#666">Opened</div>
            </div>
            <div style="background:#fff8e1;border-radius:8px;padding:12px;text-align:center">
              <div style="font-size:22px;font-weight:800;color:#f39c12">{c['open_rate']}%</div>
              <div style="font-size:11px;color:#666">Open Rate</div>
            </div>
          </div>
          <h4 style="margin:0 0 8px 0;font-size:13px;color:#27ae60">✅ Opened ({c['total_opened']})</h4>
          <table style="width:100%;border-collapse:collapse;margin-bottom:14px">
            <tr style="background:#f8f9fa">
              <th style="padding:6px 10px;text-align:left;font-size:11px;color:#666;border-bottom:2px solid #e8ecf0">Email</th>
              <th style="padding:6px 10px;text-align:left;font-size:11px;color:#666;border-bottom:2px solid #e8ecf0">Name</th>
              <th style="padding:6px 10px;text-align:left;font-size:11px;color:#666;border-bottom:2px solid #e8ecf0">First Opened</th>
              <th style="padding:6px 10px;text-align:center;font-size:11px;color:#666;border-bottom:2px solid #e8ecf0">Times</th>
            </tr>
            {opened_rows if opened_rows else '<tr><td colspan="4" style="padding:10px;color:#aaa;font-size:12px;text-align:center">No opens recorded yet</td></tr>'}
          </table>
          <h4 style="margin:0 0 8px 0;font-size:13px;color:#e74c3c">❌ Not Opened ({len(c.get('not_opened',[]))})</h4>
          <div style="background:#fef2f2;border-radius:6px;padding:10px;font-size:11px;color:#666;line-height:1.6">{not_opened_list if not_opened_list else 'Everyone opened!'}</div>
        </div>"""

    total_sent   = sum(c["total_sent"]   for c in campaigns)
    total_opened = sum(c["total_opened"] for c in campaigns)
    avg_rate     = round(total_opened / total_sent * 100, 1) if total_sent > 0 else 0

    return f"""<!DOCTYPE html>
<html><head><meta charset="UTF-8"></head>
<body style="font-family:Arial,sans-serif;background:#f0f2f5;margin:0;padding:20px">
<div style="max-width:900px;margin:0 auto">

  <div style="background:linear-gradient(135deg,#0a2342,#1a3a6b);border-radius:12px;padding:24px;margin-bottom:20px;color:#fff">
    <div style="font-size:11px;opacity:.8;margin-bottom:4px">CARGO CONSOL INDIA — WEEKLY CAMPAIGN REPORT</div>
    <div style="font-size:22px;font-weight:800">📊 Email Campaign Performance</div>
    <div style="font-size:13px;opacity:.85;margin-top:6px">Week ending {now_ist} &nbsp;|&nbsp; {len(campaigns)} campaigns</div>
  </div>

  <div style="display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin-bottom:20px">
    <div style="background:#fff;border-radius:10px;padding:16px;text-align:center;box-shadow:0 2px 8px rgba(0,0,0,.06)">
      <div style="font-size:30px;font-weight:800;color:#1565c0">{total_sent:,}</div>
      <div style="font-size:12px;color:#888;margin-top:4px">📧 Total Sent</div>
    </div>
    <div style="background:#fff;border-radius:10px;padding:16px;text-align:center;box-shadow:0 2px 8px rgba(0,0,0,.06)">
      <div style="font-size:30px;font-weight:800;color:#27ae60">{total_opened:,}</div>
      <div style="font-size:12px;color:#888;margin-top:4px">👁 Total Opened</div>
    </div>
    <div style="background:#fff;border-radius:10px;padding:16px;text-align:center;box-shadow:0 2px 8px rgba(0,0,0,.06)">
      <div style="font-size:30px;font-weight:800;color:#f39c12">{avg_rate}%</div>
      <div style="font-size:12px;color:#888;margin-top:4px">📈 Avg Open Rate</div>
    </div>
  </div>

  <div style="background:#fff;border-radius:12px;padding:20px;box-shadow:0 2px 8px rgba(0,0,0,.06);margin-bottom:20px">
    <h3 style="margin:0 0 14px 0;font-size:15px;color:#333">📋 All Campaigns Summary</h3>
    <table style="width:100%;border-collapse:collapse">
      <tr style="background:#f8f9fa">
        <th style="padding:10px 12px;text-align:left;font-size:11px;color:#666;border-bottom:2px solid #e8ecf0">Campaign</th>
        <th style="padding:10px 12px;text-align:left;font-size:11px;color:#666;border-bottom:2px solid #e8ecf0">Subject</th>
        <th style="padding:10px 12px;text-align:left;font-size:11px;color:#666;border-bottom:2px solid #e8ecf0">Sent Date</th>
        <th style="padding:10px 12px;text-align:center;font-size:11px;color:#666;border-bottom:2px solid #e8ecf0">Sent</th>
        <th style="padding:10px 12px;text-align:center;font-size:11px;color:#666;border-bottom:2px solid #e8ecf0">Opened</th>
        <th style="padding:10px 12px;text-align:center;font-size:11px;color:#666;border-bottom:2px solid #e8ecf0">Rate</th>
      </tr>
      {campaign_rows}
    </table>
  </div>

  {detail_sections}

  <div style="text-align:center;margin-top:20px;font-size:11px;color:#aaa">
    Auto-generated Weekly Report — Cargo Consol India Email Tracker<br>
    {now_ist}
  </div>
</div></body></html>"""

def main():
    print("\nCargo Consol — Weekly Campaign Report")
    print("Fetching campaign data from tracker...\n")

    try:
        campaigns = http_get(f"{TRACKER_URL}/stats")
    except Exception as e:
        print(f"ERROR fetching stats: {e}")
        return

    if not campaigns:
        print("No campaigns found yet.")
        return

    print(f"Found {len(campaigns)} campaigns")
    token   = get_token()
    now_ist = (datetime.now(timezone.utc) + timedelta(hours=5,minutes=30)).strftime("%d %b %Y")

    # Fetch detailed stats per campaign
    detailed = []
    for c in campaigns:
        try:
            detail = http_get(f"{TRACKER_URL}/stats/{c['campaign_id']}")
            detailed.append(detail)
            print(f"  {c['campaign_id']}: {detail['total_sent']} sent, {detail['total_opened']} opened ({detail['open_rate']}%)")
        except Exception as e:
            print(f"  Error fetching {c['campaign_id']}: {e}")

    html    = build_report_html(detailed)
    subject = f"📊 Weekly Email Campaign Report — {now_ist} | Cargo Consol India"

    print(f"\nSending report to {REPORT_TO}...")
    try:
        send_report(token, subject, html)
        print("✅ Report sent!")
    except Exception as e:
        print(f"❌ Failed: {e}")

if __name__ == "__main__":
    main()

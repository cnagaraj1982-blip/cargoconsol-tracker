#!/usr/bin/env python3
"""
Cargo Consol — Email Open Tracker
Tracks email opens via 1x1 pixel
Stores: recipient, campaign, opened_at, ip, user_agent
"""

from flask import Flask, request, send_file, jsonify
import sqlite3
import os
import io
import base64
from datetime import datetime, timezone, timedelta

app = Flask(__name__)
DB  = os.path.join(os.path.dirname(__file__), "tracking.db")

# 1x1 transparent GIF
PIXEL = base64.b64decode(
    "R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7"
)

def get_db():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with get_db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS opens (
                id           INTEGER PRIMARY KEY AUTOINCREMENT,
                tracking_id  TEXT NOT NULL,
                email        TEXT,
                name         TEXT,
                campaign     TEXT,
                opened_at    TEXT NOT NULL,
                ip           TEXT,
                user_agent   TEXT,
                city         TEXT,
                country      TEXT
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS campaigns (
                id           INTEGER PRIMARY KEY AUTOINCREMENT,
                campaign_id  TEXT UNIQUE NOT NULL,
                campaign_name TEXT,
                subject      TEXT,
                sent_at      TEXT,
                total_sent   INTEGER DEFAULT 0
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS recipients (
                id           INTEGER PRIMARY KEY AUTOINCREMENT,
                tracking_id  TEXT UNIQUE NOT NULL,
                campaign_id  TEXT,
                email        TEXT,
                name         TEXT,
                sent_at      TEXT
            )
        """)
        conn.commit()

init_db()

# ── Pixel endpoint ────────────────────────────────────────────────────────────
@app.route("/open")
def track_open():
    tracking_id = request.args.get("id", "")
    now_utc     = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    ip          = request.headers.get("X-Forwarded-For", request.remote_addr)
    ua          = request.headers.get("User-Agent", "")

    if tracking_id:
        # Get recipient info
        with get_db() as conn:
            rec = conn.execute(
                "SELECT * FROM recipients WHERE tracking_id=?", (tracking_id,)
            ).fetchone()

            email    = rec["email"]    if rec else ""
            name     = rec["name"]     if rec else ""
            campaign = rec["campaign_id"] if rec else ""

            conn.execute("""
                INSERT INTO opens (tracking_id, email, name, campaign, opened_at, ip, user_agent)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (tracking_id, email, name, campaign, now_utc, ip, ua))
            conn.commit()

    # Return transparent pixel
    return send_file(
        io.BytesIO(PIXEL),
        mimetype="image/gif",
        as_attachment=False
    )

# ── Register campaign ─────────────────────────────────────────────────────────
@app.route("/campaign/register", methods=["POST"])
def register_campaign():
    data = request.json
    with get_db() as conn:
        conn.execute("""
            INSERT OR REPLACE INTO campaigns (campaign_id, campaign_name, subject, sent_at, total_sent)
            VALUES (?, ?, ?, ?, ?)
        """, (
            data["campaign_id"],
            data.get("campaign_name", ""),
            data.get("subject", ""),
            datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S"),
            data.get("total_sent", 0)
        ))
        conn.commit()
    return jsonify({"status": "ok"})

# ── Register recipient ────────────────────────────────────────────────────────
@app.route("/recipient/register", methods=["POST"])
def register_recipient():
    data = request.json
    with get_db() as conn:
        conn.execute("""
            INSERT OR REPLACE INTO recipients (tracking_id, campaign_id, email, name, sent_at)
            VALUES (?, ?, ?, ?, ?)
        """, (
            data["tracking_id"],
            data["campaign_id"],
            data["email"],
            data.get("name", ""),
            datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
        ))
        conn.commit()
    return jsonify({"status": "ok"})

# ── Campaign stats ────────────────────────────────────────────────────────────
@app.route("/stats/<campaign_id>")
def campaign_stats(campaign_id):
    with get_db() as conn:
        camp = conn.execute(
            "SELECT * FROM campaigns WHERE campaign_id=?", (campaign_id,)
        ).fetchone()

        if not camp:
            return jsonify({"error": "Campaign not found"}), 404

        # All recipients
        recipients = conn.execute(
            "SELECT * FROM recipients WHERE campaign_id=?", (campaign_id,)
        ).fetchall()

        # All opens (unique by email)
        opens = conn.execute("""
            SELECT email, name, MIN(opened_at) as first_open, COUNT(*) as open_count
            FROM opens WHERE campaign=?
            GROUP BY email
        """, (campaign_id,)).fetchall()

        opened_emails = {o["email"] for o in opens}

        not_opened = [
            {"email": r["email"], "name": r["name"]}
            for r in recipients
            if r["email"] not in opened_emails
        ]

        total_sent   = len(recipients)
        total_opened = len(opens)
        open_rate    = round((total_opened / total_sent * 100), 1) if total_sent > 0 else 0

        return jsonify({
            "campaign":     dict(camp),
            "total_sent":   total_sent,
            "total_opened": total_opened,
            "open_rate":    open_rate,
            "opened": [dict(o) for o in opens],
            "not_opened": not_opened
        })

# ── All campaigns summary ─────────────────────────────────────────────────────
@app.route("/stats")
def all_stats():
    with get_db() as conn:
        camps = conn.execute(
            "SELECT * FROM campaigns ORDER BY sent_at DESC"
        ).fetchall()
        result = []
        for c in camps:
            total_sent = conn.execute(
                "SELECT COUNT(*) as n FROM recipients WHERE campaign_id=?", (c["campaign_id"],)
            ).fetchone()["n"]
            total_opened = conn.execute(
                "SELECT COUNT(DISTINCT email) as n FROM opens WHERE campaign=?", (c["campaign_id"],)
            ).fetchone()["n"]
            open_rate = round((total_opened / total_sent * 100), 1) if total_sent > 0 else 0
            result.append({
                **dict(c),
                "total_sent":   total_sent,
                "total_opened": total_opened,
                "open_rate":    open_rate
            })
        return jsonify(result)

# ── Health check ──────────────────────────────────────────────────────────────
@app.route("/")
def health():
    return jsonify({"status": "Cargo Consol Tracker Running ✅"})

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)

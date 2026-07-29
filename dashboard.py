"""
dashboard.py - now backed by a real database (review_agent.db).

Run setup_db.py FIRST if you haven't already (creates the database).
Then run this with: python dashboard.py
Then open: http://127.0.0.1:5000

Try clicking Approve/Reject, then stop the server (Ctrl+C) and start
it again - the statuses should now still be there. That's the whole
point of this step.
"""

import json
import sqlite3
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for

app = Flask(__name__)


def get_connection():
    # sqlite3.Row lets us access columns by name (row["reviewer_name"])
    # instead of only by position (row[1]) - and Jinja2 in our template
    # can read those the same way it reads dictionary/object values.
    connection = sqlite3.connect("review_agent.db")
    connection.row_factory = sqlite3.Row
    return connection


def load_config():
    with open("config.json", "r", encoding="utf-8") as f:
        return json.load(f)


def load_reviews(filter_type="all"):
    connection = get_connection()

    if filter_type == "escalated":
        query = "SELECT * FROM reviews WHERE escalated = 1"
    elif filter_type == "approved":
        query = "SELECT * FROM reviews WHERE status = 'approved'"
    elif filter_type == "rejected":
        query = "SELECT * FROM reviews WHERE status = 'rejected'"
    else:
        query = "SELECT * FROM reviews"

    rows = connection.execute(query).fetchall()
    connection.close()
    return rows


def count_reviews():
    """Returns counts for each filter option, e.g. 'Approved (2)'."""
    connection = get_connection()
    total = connection.execute("SELECT COUNT(*) FROM reviews").fetchone()[0]
    escalated = connection.execute(
        "SELECT COUNT(*) FROM reviews WHERE escalated = 1"
    ).fetchone()[0]
    approved = connection.execute(
        "SELECT COUNT(*) FROM reviews WHERE status = 'approved'"
    ).fetchone()[0]
    rejected = connection.execute(
        "SELECT COUNT(*) FROM reviews WHERE status = 'rejected'"
    ).fetchone()[0]
    connection.close()
    return total, escalated, approved, rejected


VALID_FILTERS = ("all", "escalated", "approved", "rejected")


@app.route("/")
def home():
    # request.args reads values from the URL's query string, e.g.
    # /?filter=escalated - different from request.form, which reads
    # data submitted by a <form>. This is a GET-style parameter, not
    # something the user typed into a field.
    #
    # .get("filter", "all") means: if there's no "?filter=..." in the
    # URL at all, default to "all" instead of erroring out.
    current_filter = request.args.get("filter", "all")

    # Guard against someone typing an unexpected value into the URL
    # by hand (e.g. /?filter=banana) - fall back to "all" instead of
    # letting an invalid filter reach the database query.
    if current_filter not in VALID_FILTERS:
        current_filter = "all"

    reviews = load_reviews(filter_type=current_filter)
    total_count, escalated_count, approved_count, rejected_count = count_reviews()
    config = load_config()

    return render_template("dashboard.html", reviews=reviews,
                            business_name=config["business_name"],
                            active_page="dashboard",
                            current_filter=current_filter,
                            total_count=total_count,
                            escalated_count=escalated_count,
                            approved_count=approved_count,
                            rejected_count=rejected_count)


@app.route("/history")
def history():
    connection = get_connection()
    # Newest first, so the most recent decision is always at the top.
    entries = connection.execute(
        "SELECT * FROM history ORDER BY id DESC"
    ).fetchall()
    connection.close()

    config = load_config()
    return render_template("history.html", entries=entries,
                            business_name=config["business_name"],
                            active_page="history")


@app.route("/update", methods=["POST"])
def update():
    review_id = request.form.get("review_id")
    action = request.form.get("action")
    # This is whatever text is currently in the textarea - if the
    # owner edited it before clicking a button, this is the edited
    # version; if they didn't touch it, it's just the original draft.
    edited_text = request.form.get("draft_reply")

    connection = get_connection()
    # The "?" placeholders are important - sqlite3 safely inserts the
    # actual values in their place. Never build SQL by pasting strings
    # together directly (e.g. f"...WHERE id = '{review_id}'") - that
    # opens the door to a SQL injection attack. Always use "?" like this.
    connection.execute(
        "UPDATE reviews SET status = ?, draft_reply = ? WHERE id = ?",
        (action, edited_text, review_id)
    )

    # Look up the reviewer's name so the history entry is readable
    # on its own, without needing to look anything else up later.
    row = connection.execute(
        "SELECT reviewer_name FROM reviews WHERE id = ?", (review_id,)
    ).fetchone()
    reviewer_name = row["reviewer_name"] if row else "Unknown"

    timestamp = datetime.now().strftime("%b %d, %Y %I:%M %p")
    connection.execute(
        "INSERT INTO history (review_id, reviewer_name, action, draft_text, timestamp) VALUES (?, ?, ?, ?, ?)",
        (review_id, reviewer_name, action, edited_text, timestamp)
    )

    connection.commit()
    connection.close()

    print(f"Review {review_id} marked as {action}")

    return redirect(url_for("home"))


@app.route("/save-draft", methods=["POST"])
def save_draft():
    """
    Auto-save endpoint. Unlike /update, this does NOT redirect or
    reload the page - it just quietly saves the current textarea
    text in the background when the owner clicks away from it, so
    edits survive even if they never click Approve on that review.

    request.get_json() reads data sent as JSON instead of a normal
    form submission - that's what the JavaScript in index.html sends.
    """
    data = request.get_json()
    review_id = data.get("review_id")
    draft_text = data.get("draft_reply")

    connection = get_connection()
    # Note: only draft_reply is updated here - status is left alone.
    # Auto-saving text should never silently change approval status.
    connection.execute(
        "UPDATE reviews SET draft_reply = ? WHERE id = ?",
        (draft_text, review_id)
    )
    connection.commit()
    connection.close()

    print(f"Auto-saved edit for review {review_id}")

    # Returning a small JSON response instead of a redirect, since
    # this isn't a normal page navigation - just a background save.
    return {"success": True}


if __name__ == "__main__":
    app.run(debug=True)

"""
generate_drafts.py - generates real AI drafts for any review in the
database that doesn't have one yet, and saves them back into the DB.

Run setup_db.py first (if you haven't), then run this with:
    python generate_drafts.py

This is the same drafting logic as your original generate_replies.py,
just saving results into review_agent.db instead of printing them.
"""

import sqlite3
import json
import os
from anthropic import Anthropic
from dotenv import load_dotenv

load_dotenv()
client = Anthropic(api_key=os.environ.get("ANTHROPIC_API_KEY"))


def load_json_file(filepath):
    with open(filepath, "r", encoding="utf-8") as f:
        return json.load(f)


def is_escalated(review_text, escalation_keywords):
    text_lower = review_text.lower()
    return any(keyword in text_lower for keyword in escalation_keywords)


def draft_reply(review, config, escalated=False):
    base_prompt = f"""You are drafting a public reply to a Google review for
{config['business_name']}, a {config['business_type']}.

Tone to use: {config['tone']}
Staff members who work here (only mention if the review mentions them):
{', '.join(config['staff_names'])}
Phrases to NEVER use: {', '.join(config['phrases_to_avoid'])}
Sign off the reply with: {config['signoff']}

Here is the review to reply to:
Reviewer name: {review['reviewer_name']}
Star rating: {review['star_rating']} out of 5
Review text: "{review['review_text']}\""""

    if escalated:
        caution_rules = """

This review mentions something sensitive (a complaint, refund request,
legal threat, injury, or similar). Follow these extra rules:
- Do NOT admit fault or apologize for anything specific
- Do NOT promise a refund, discount, or any specific action
- Do NOT get defensive or argue with the reviewer publicly
- Simply acknowledge their experience calmly and ask them to reach out
  directly (by phone or email) so the owner can look into it personally
- Keep it short, professional, and de-escalating
- This draft WILL be reviewed and edited by the business owner before
  anything is posted, so it's okay to keep it general"""
        prompt = base_prompt + caution_rules + """

Write ONLY the reply text, nothing else. Keep it under 60 words."""
    else:
        prompt = base_prompt + """

Write ONLY the reply text, nothing else. Keep it under 60 words.
Reply directly to what the reviewer said - don't be generic."""

    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=200,
        messages=[{"role": "user", "content": prompt}],
    )
    return response.content[0].text


def main():
    config = load_json_file("config.json")

    connection = sqlite3.connect("review_agent.db")
    connection.row_factory = sqlite3.Row

    # Only grab reviews that don't have a draft yet - so re-running
    # this script doesn't waste API calls regenerating drafts you
    # (or the owner) may have already approved or edited.
    rows = connection.execute(
        "SELECT * FROM reviews WHERE draft_reply IS NULL"
    ).fetchall()

    print(f"Found {len(rows)} review(s) needing a draft.")

    for row in rows:
        review = dict(row)
        escalated = is_escalated(review["review_text"], config["escalation_keywords"])

        print(f"Drafting reply for {review['reviewer_name']}"
              f"{' (ESCALATED)' if escalated else ''}...")

        reply = draft_reply(review, config, escalated=escalated)

        connection.execute(
            "UPDATE reviews SET draft_reply = ?, escalated = ? WHERE id = ?",
            (reply, 1 if escalated else 0, review["id"])
        )
        connection.commit()

    connection.close()
    print("Done. Drafts saved to review_agent.db")


if __name__ == "__main__":
    main()

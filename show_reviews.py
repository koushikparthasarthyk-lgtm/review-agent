"""
show_reviews.py - loads the fake reviews and displays them as a real
styled web page, using the template in templates/index.html.

Run it with: python show_reviews.py
Then open: http://127.0.0.1:5000
"""

import json
from flask import Flask, render_template

app = Flask(__name__)


def load_reviews():
    with open("fake_reviews.json", "r", encoding="utf-8") as f:
        return json.load(f)


@app.route("/")
def home():
    reviews = load_reviews()

    # render_template looks in the "templates" folder for index.html,
    # and passes our Python variable "reviews" into it - inside the
    # HTML file, it becomes available as {{ reviews }} / the for-loop
    # we wrote there.
    return render_template("index.html", reviews=reviews)


if __name__ == "__main__":
    app.run(debug=True)

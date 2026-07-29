"""
hello.py - the smallest possible Flask app

This is NOT connected to your review agent yet - it's just to learn
what Flask is and how it works, one piece at a time.

Run it with: python hello.py
Then open a browser and go to: http://127.0.0.1:5000
"""

from flask import Flask

# This creates your "app" - think of it as the whole web server.
# __name__ just tells Flask where this file lives, so it's always
# written exactly like this.
app = Flask(__name__)


# This is a "route". It tells Flask: "when someone visits the
# homepage (the '/' address), run the function right below this."
# The @app.route(...) line is called a "decorator" - just think of
# it as a label that connects a URL to a function.
@app.route("/")
def home():
    # Whatever this function returns is what shows up in the browser.
    return "Hello! Your Flask server is working."


# This is a SECOND route, at a different address: /about
@app.route("/about")
def about():
    return "This is the about page. Notice the URL changed to /about."


# This block only runs when you run this file directly
# (as opposed to importing it from somewhere else).
if __name__ == "__main__":
    # debug=True means Flask will auto-restart when you save changes,
    # and show helpful error pages if something breaks. Only use
    # debug=True while developing - never in a real live product.
    app.run(debug=True)

import os

from dotenv import load_dotenv
from flask import Flask

load_dotenv()

app = Flask(__name__)


@app.route("/")
def welcome():
    return "Welcome to COMP3900 Capstone Project!"


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=os.getenv("BACKEND_PORT"))

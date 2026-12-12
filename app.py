import os
import re
import time
from collections import Counter
from random import randint
from datetime import date

import psycopg
from psycopg.rows import dict_row
from flask import Flask, jsonify, render_template, request, send_from_directory, session

# When running locally
# from dotenv import load_dotenv
# load_dotenv()

SECRET_KEY = os.environ.get("SECRET_KEY", "dev-only-change-me")
DATABASE_URL = os.environ["DATABASE_URL"]  # Neon connection string
IMAGE_DIR = "images"
LEADERBOARD_SIZE = 10

# One entry per day. Key = YYYY-MM-DD. Answer stays on the server only.
PUZZLES = { # Server date is used
    "2026-10-29": {"image": "2026-10-29.png", "answer": "Foreign Exchange"},
    "2026-10-30": {"image": "2026-10-30.png", "answer": "Pink Slip"},
    "2026-10-31": {"image": "2026-10-31.png", "answer": "Ice breaker"},
    "2026-11-01": {"image": "2026-11-01.png", "answer": "Forget it"},
    "2026-11-02": {"image": "2026-11-02.png", "answer": "Step father"},
    "2026-11-03": {"image": "2026-11-03.png", "answer": "a picture is worth a thousand words"},
    "2026-11-04": {"image": "2026-11-04.png", "answer": "Top secret"},
    "2026-11-05": {"image": "2026-11-05.png", "answer": "Plot Twist"},
    "2026-11-06": {"image": "2026-11-06.png", "answer": "Internet Explorer"},
    "2026-11-07": {"image": "2026-11-07.png", "answer": "Try to understand"},
    "2026-11-08": {"image": "2026-11-08.png", "answer": "Condescending"},
    "2026-11-11": {"image": "2026-11-11.png", "answer": "For instance"},
    "2026-11-14": {"image": "2026-11-14.png", "answer": "Fall in line"},
    "2026-11-15": {"image": "2026-11-15.png", "answer": "one step forward two steps back", "input-hints": ["What do we say when you progress then regress?"]},
    "2026-11-16": {"image": "2026-11-16.png", "answer": "MIT", "input-hints": ["Relates to formulas and a school", "Which school did Howard Wolowitz go to?"]},
    "2026-11-17": {"image": "2026-11-17.png", "answer": "Raining cats and dogs"},
    "2026-11-18": {"image": "2026-11-18.png", "answer": "Piece of cake"},
    "2026-11-19": {"image": "2026-11-19.png", "answer": "A watched pot never boils", "input-hints": ["Two things are happening to the pot", "The pot is being observed so it doesnt?"]},
    "2026-11-20": {"image": "2026-11-20.png", "answer": "Dont put all your eggs in one basket"},
    "2026-11-21": {"image": "2026-11-21.png", "answer": "Couch potato"},
    "2026-11-24": {"image": "2026-11-24.png", "answer": "Bill Gates"},
    "2026-11-25": {"image": "2026-11-25.png", "answer": "Time flies"},
    "2026-11-26": {"image": "2026-11-26.png", "answer": "Black sheep"},
    "2026-11-28": {"image": "2026-11-28.png", "answer": "Spilling the beans"},
    "2026-11-29": {"image": "2026-11-29.png", "answer": "Elton John"},
    "2026-11-30": {"image": "2026-11-30.png", "answer": "Barking up the wrong tree"},
    "2026-12-01": {"image": "2026-12-01.png", "answer": "Cold shoulder"},
    "2026-12-06": {"image": "2026-12-06.png", "answer": "Top secret"},
    "2026-12-07": {"image": "2026-12-07.png", "answer": "Daniel Radcliffe", "input-hints": ["What is Dan doing?", "I was once a young wizard"]},
    "2026-12-08": {"image": "2026-12-08.png", "answer": "When days are dark friends are few"},
    "2026-12-09": {"image": "2026-12-09.png", "answer": "Look back in anger", "input-hints": ["What do we do when we are angry?", "Read it backwards"]},
    "2026-12-10": {"image": "2026-12-10.png", "answer": "Brad Pitt", "input-hints": ["What is inside a most fruit?", "I am an actor"]},
    "2026-12-11": {"image": "2026-12-11.png", "answer": "Dont count your chickens before they hatch"},
    "2026-12-12": {"image": "2026-12-12.png", "answer": "Cardi B", "input-hints": ["I am a famous rapper", "Bodak Yellow"]},
    "2026-12-13": {"image": "2026-12-13.png", "answer": "The Nile River", "input-hints": ["The player is in ...?", "Last card on a poker table?"]},
    "2026-12-14": {"image": "2026-12-14.png", "answer": "President Mandela"},
    "2026-12-15": {"image": "2026-12-15.png", "answer": "The oracle of omaha", "input-hints": ["I once had a friend name Charlie", "I was rich"]},
    "2026-12-16": {"image": "2026-12-16.png", "answer": "Marshall Mathers"},
    "2026-12-17": {"image": "2026-12-17.png", "answer": "Running on empty"},
    "2026-12-18": {"image": "2026-12-18.png", "answer": "Lion King"},
    "2026-12-19": {"image": "2026-12-19.png", "answer": "Finding Nemo"},
    "2026-12-20": {"image": "2026-12-20.png", "answer": "The big apple"},
    "2026-12-21": {"image": "2026-12-21.png", "answer": "Beyonce"},
    "2026-12-22": {"image": "2026-12-22.png", "answer": "Ed Sheeran", "input-hints": ["I am a singer", "I have ginger hair"]},
    "2026-12-23": {"image": "2026-12-23.png", "answer": "Crying over spilled milk"},
    "2026-12-24": {"image": "2026-12-24.png", "answer": "Once in a blue moon"},
    "2026-12-25": {"image": "2026-12-25.png", "answer": "Letting the cat out of the bag"},
    "2026-12-26": {"image": "2026-12-26.png", "answer": "Head over heels", "input-hints": ["What are those red things?", "Where is the face?"]},
    "2026-12-27": {"image": "2026-12-27.png", "answer": "Under the weather"},
    "2026-12-28": {"image": "2026-12-28.png", "answer": "Hitting the sack"},
    "2026-12-29": {"image": "2026-12-29.png", "answer": "Hitting the nail on the head"},
    "2026-12-30": {"image": "2026-12-30.png", "answer": "Cost an arm and a leg"},
}
FALLBACK_DATE = "2026-11-15"  # used if today has no puzzle yet
# -------------------------------------------------------------------------

CORRECT = "ok"          # green
PRESENT = "present"     # yellow
CONTAINS = "contains"   # orange
ABSENT = "absent"       # grey
MIN_CONTAINED_LENGTH = 3  # ignore tiny answer words like "a" or "is"

MAX_GUESS_WORDS = 9
MAX_GUESS_CHARS = 50
MAX_HISTORY = 5
HINT_CODES = {CORRECT: "o", PRESENT: "p", CONTAINS: "c", ABSENT: "a"}
HINT_NAMES = {code: name for name, code in HINT_CODES.items()}

app = Flask(__name__)
app.secret_key = SECRET_KEY

def get_db():
    """Open a Neon connection. Use `with get_db() as db:` - it commits and closes on exit."""
    return psycopg.connect(DATABASE_URL, row_factory=dict_row) # type: ignore

def init_db():
    with get_db() as db:
        db.execute(
            """CREATE TABLE IF NOT EXISTS scores (
                   id SERIAL PRIMARY KEY,
                   puzzle_date TEXT NOT NULL,
                   name TEXT NOT NULL,
                   seconds REAL NOT NULL,
                   guesses INTEGER NOT NULL,
                   created_at TIMESTAMPTZ DEFAULT NOW()
               )"""
        )
        db.execute(
            "CREATE INDEX IF NOT EXISTS scores_date_seconds ON scores (puzzle_date, seconds)"
        )

def today_key():
    key = date.today().isoformat()
    return key if key in PUZZLES else FALLBACK_DATE

def normalize(text):
    """Case-insensitive, ignores punctuation and extra spaces."""
    text = re.sub(r"[^a-z0-9\s]", "", text.lower())
    return re.sub(r"\s+", " ", text).strip()

def score_guess(guess_words, answer_words):
    hints = [ABSENT] * len(guess_words)
    remaining = Counter()

    # Pass 1: exact position matches (green); count unmatched answer words
    for i, answer_word in enumerate(answer_words):
        if i < len(guess_words) and guess_words[i] == answer_word:
            hints[i] = CORRECT
        else:
            remaining[answer_word] += 1

    # Pass 2: right word, wrong place (yellow), limited by remaining count
    for i, guess_word in enumerate(guess_words):
        if hints[i] == CORRECT:
            continue
        if remaining[guess_word] > 0:
            hints[i] = PRESENT
            remaining[guess_word] -= 1

    # Pass 3: guess word contains an unmatched answer word (orange)
    for i, guess_word in enumerate(guess_words):
        if hints[i] != ABSENT:
            continue
        for answer_word in remaining:
            if (
                remaining[answer_word] > 0
                and len(answer_word) >= MIN_CONTAINED_LENGTH
                and answer_word in guess_word
            ):
                hints[i] = CONTAINS
                remaining[answer_word] -= 1
                break

    return hints

@app.route("/")
def index():
    return render_template("index.html", word_count=len(PUZZLES[today_key()]["answer"].split()))

@app.route("/health")
def health():
    return "ok"

@app.route("/previous_answers")
def previous_answers():
    key = today_key()
    shown_answers = []
    for date_key in sorted(PUZZLES.keys()): 
        if key > date_key:  # only show past puzzles, not today or future
            shown_answers.append((date_key, PUZZLES[date_key]["answer"]))
    return render_template("previous_answers.html", shown_answers=shown_answers[-9:][::-1]) # show last 9 previous answers

@app.route("/image")
def image():
    requested = request.args.get("date")                    # e.g. /image?date=2026-11-01
    puzzle_key = requested if requested in PUZZLES else today_key()
    if puzzle_key > today_key():                            # never reveal a future puzzle
        puzzle_key = today_key()
    return send_from_directory(IMAGE_DIR, PUZZLES[puzzle_key]["image"])

@app.route("/state")
def state():
    key = today_key()
    start_time = session.get("start_" + key)
    return jsonify(
        started=start_time is not None,
        done=bool(session.get("done_" + key)),
        name=session.get("name", ""),
        elapsed=(time.time() - start_time) if start_time else 0,
        max_words=max(MAX_GUESS_WORDS, len(normalize(PUZZLES[key]["answer"]).split())),
        max_chars=max(MAX_GUESS_CHARS, len(normalize(PUZZLES[key]["answer"]))),
        history=[
            {"words": words.split(), "hints": [HINT_NAMES[c] for c in codes]}
            for words, codes in session.get("history_" + key, [])
        ][-MAX_HISTORY:],        
    )

@app.route("/start", methods=["POST"])
def start():
    key = today_key()
    name = (request.json or {}).get("name", "").strip()[:20]
    if not name:
        return jsonify(error="Enter a name first"), 400
    if session.get("done_" + key):
        return jsonify(error="You already finished today's puzzle"), 400
    session["name"] = name

    session.setdefault("start_" + key, time.time())
    session["guesses_" + key] = session.get("guesses_" + key, 0)
    elapsed = time.time() - session["start_" + key]

    for old in [k for k in session if k.startswith("history_") and k != "history_" + key]:
        session.pop(old)

    return jsonify(ok=True, elapsed=elapsed, word_count=len(PUZZLES[today_key()]["answer"].split()))

@app.route("/guess", methods=["POST"])
def guess():
    key = today_key()
    start_time = session.get("start_" + key)
    if start_time is None:
        return jsonify(error="Press Start first"), 400
    if session.get("done_" + key):
        return jsonify(error="Already finished"), 400

    guess_text = (request.json or {}).get("guess", "")
    answer_words = normalize(PUZZLES[key]["answer"]).split()
    guess_words = normalize(guess_text).split()

    session["guesses_" + key] += 1

    input_hint = None
    if session["guesses_" + key] >= 5:
        temp = PUZZLES.get(key, {}).get("input-hints", [])
        input_hint = temp[0] if temp else None
    if session["guesses_" + key] >= 10:
        temp = PUZZLES.get(key, {}).get("input-hints", [])
        input_hint = temp[1] if temp and len(temp) > 1 else input_hint

    # Wordle-style hint: which word positions are right
    hints = score_guess(guess_words, answer_words)

    # Save the guess and its hints in session history
    hint_codes = [
        HINT_CODES[hint] if hint in HINT_CODES else hint
        for hint in hints
    ]
    history_key = "history_" + key
    guess_history = session.get(history_key, [])
    guess_history.append((" ".join(guess_words), hint_codes))
    session[history_key] = guess_history
    
    if guess_words == answer_words:
        seconds = round(time.time() - start_time, 2)
        session["done_" + key] = True
        with get_db() as db:
            db.execute(
                "INSERT INTO scores (puzzle_date, name, seconds, guesses) VALUES (%s, %s, %s, %s)",
                (key, str(session["name"])+str(randint(9999, 99999)), seconds, session["guesses_" + key]),
            )
        return jsonify(correct=True, seconds=seconds, guesses=session["guesses_" + key], hints=hints, words=guess_words)

    return jsonify(correct=False, hints=hints, words=guess_words, guesses=session["guesses_" + key], input_hint=input_hint)

@app.route("/leaderboard")
def leaderboard():
    key = today_key()
    with get_db() as db:
        rows = db.execute(
            "SELECT name, seconds, guesses FROM scores WHERE puzzle_date = %s "
            "ORDER BY seconds ASC, guesses ASC LIMIT %s",
            (key, LEADERBOARD_SIZE),
        ).fetchall()
    return jsonify(rows)

init_db()

if __name__ == "__main__":
    DEBUG = os.environ.get("FLASK_DEBUG", "0") == "1"
    app.run(debug=True)
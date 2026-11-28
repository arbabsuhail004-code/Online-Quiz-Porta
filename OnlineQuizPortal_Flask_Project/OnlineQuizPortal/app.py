from flask import Flask, render_template, request, redirect, url_for, session, flash
import sqlite3
from functools import wraps
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = "replace-this-secret-key-before-deployment"
DATABASE = "database.db"

QUIZZES = [
    {
        "id": 1,
        "title": "Python Basics",
        "questions": [
            {"question": "Which keyword defines a function in Python?", "options": ["func", "def", "function", "define"], "answer": 1},
            {"question": "Which data type stores True or False?", "options": ["int", "str", "bool", "list"], "answer": 2},
            {"question": "Which symbol is used for comments in Python?", "options": ["//", "/*", "#", "--"], "answer": 2},
            {"question": "What is the output of 3 ** 2?", "options": ["6", "9", "8", "5"], "answer": 1},
            {"question": "Which collection is ordered and changeable?", "options": ["tuple", "set", "list", "frozenset"], "answer": 2},
        ]
    },
    {
        "id": 2,
        "title": "Web Technology",
        "questions": [
            {"question": "What does HTML stand for?", "options": ["Hyper Text Markup Language", "High Text Machine Language", "Home Tool Markup Language", "Hyperlinks Text Mode Language"], "answer": 0},
            {"question": "Which tag creates a hyperlink?", "options": ["<link>", "<a>", "<href>", "<url>"], "answer": 1},
            {"question": "Which language styles web pages?", "options": ["SQL", "CSS", "Python", "C"], "answer": 1},
            {"question": "Which tag is used for the largest heading?", "options": ["<h6>", "<head>", "<h1>", "<title>"], "answer": 2},
            {"question": "Which attribute gives an image path?", "options": ["href", "src", "alt", "path"], "answer": 1},
        ]
    }
]

def connect_db():
    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row
    return connection

def initialize_database():
    connection = connect_db()
    connection.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL,
            failed_attempts INTEGER DEFAULT 0,
            is_blocked INTEGER DEFAULT 0
        )
    """)
    connection.execute("""
        CREATE TABLE IF NOT EXISTS attempts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            quiz_id INTEGER NOT NULL,
            score INTEGER NOT NULL,
            total_marks INTEGER NOT NULL,
            percentage REAL NOT NULL,
            grade TEXT NOT NULL,
            attempted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(user_id, quiz_id)
        )
    """)
    existing = connection.execute("SELECT COUNT(*) AS count FROM users").fetchone()["count"]
    if existing == 0:
        demo_users = [
            ("teacher", generate_password_hash("teacher123"), "teacher"),
            ("arbab", generate_password_hash("12345"), "student")
        ]
        connection.executemany(
            "INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)",
            demo_users
        )
    connection.commit()
    connection.close()

def login_required(role=None):
    def decorator(view_function):
        @wraps(view_function)
        def wrapped(*args, **kwargs):
            if "user_id" not in session:
                return redirect(url_for("login"))
            if role and session.get("role") != role:
                flash("You are not authorized to open that page.", "error")
                return redirect(url_for("dashboard"))
            return view_function(*args, **kwargs)
        return wrapped
    return decorator

def get_quiz(quiz_id):
    return next((quiz for quiz in QUIZZES if quiz["id"] == quiz_id), None)

def calculate_result(quiz, submitted_answers):
    score = 0
    for index, question in enumerate(quiz["questions"]):
        selected_answer = int(submitted_answers[index])
        if selected_answer == question["answer"]:
            score += 4
        else:
            score -= 1

    total_marks = len(quiz["questions"]) * 4
    percentage = (score / total_marks) * 100
    if percentage >= 80:
        grade = "A"
    elif percentage >= 60:
        grade = "B"
    elif percentage >= 40:
        grade = "C"
    else:
        grade = "Fail"
    return score, total_marks, percentage, grade

@app.route("/")
def home():
    if "user_id" in session:
        return redirect(url_for("dashboard"))
    return redirect(url_for("login"))

@app.route("/login", methods=["GET", "POST"])
def login():
    if "user_id" in session:
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        connection = connect_db()
        user = connection.execute(
            "SELECT * FROM users WHERE username = ?", (username,)
        ).fetchone()

        if not user:
            flash("Invalid username or password.", "error")
        elif user["is_blocked"]:
            flash("This account is blocked after 3 failed login attempts.", "error")
        elif check_password_hash(user["password_hash"], password):
            connection.execute(
                "UPDATE users SET failed_attempts = 0 WHERE id = ?", (user["id"],)
            )
            connection.commit()
            session.clear()
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            session["role"] = user["role"]
            connection.close()
            return redirect(url_for("dashboard"))
        else:
            new_attempts = user["failed_attempts"] + 1
            blocked = 1 if new_attempts >= 3 else 0
            connection.execute(
                "UPDATE users SET failed_attempts = ?, is_blocked = ? WHERE id = ?",
                (new_attempts, blocked, user["id"])
            )
            connection.commit()
            if blocked:
                flash("Account blocked after 3 failed attempts.", "error")
            else:
                flash(f"Invalid password. Failed attempts: {new_attempts}/3.", "error")
        connection.close()

    return render_template("login.html")

@app.route("/dashboard")
@login_required()
def dashboard():
    if session["role"] == "teacher":
        connection = connect_db()
        rows = connection.execute("""
            SELECT users.username, attempts.quiz_id, attempts.score,
                   attempts.total_marks, attempts.percentage, attempts.grade,
                   attempts.attempted_at
            FROM attempts
            JOIN users ON users.id = attempts.user_id
            ORDER BY attempts.attempted_at DESC
        """).fetchall()
        connection.close()
        results = []
        for row in rows:
            quiz = get_quiz(row["quiz_id"])
            results.append({
                "username": row["username"],
                "quiz_title": quiz["title"] if quiz else "Quiz",
                "score": row["score"],
                "total_marks": row["total_marks"],
                "percentage": round(row["percentage"], 2),
                "grade": row["grade"],
                "attempted_at": row["attempted_at"]
            })
        return render_template("teacher_dashboard.html", results=results)

    connection = connect_db()
    attempted_rows = connection.execute(
        "SELECT quiz_id, score, total_marks, percentage, grade FROM attempts WHERE user_id = ?",
        (session["user_id"],)
    ).fetchall()
    connection.close()
    attempted = {row["quiz_id"]: row for row in attempted_rows}
    quiz_list = []
    for quiz in QUIZZES:
        quiz_list.append({
            "id": quiz["id"],
            "title": quiz["title"],
            "questions": len(quiz["questions"]),
            "total_marks": len(quiz["questions"]) * 4,
            "attempted": quiz["id"] in attempted,
            "result": attempted.get(quiz["id"])
        })
    return render_template("student_dashboard.html", quizzes=quiz_list)

@app.route("/quiz/<int:quiz_id>", methods=["GET", "POST"])
@login_required("student")
def attempt_quiz(quiz_id):
    quiz = get_quiz(quiz_id)
    if not quiz:
        flash("Quiz not found.", "error")
        return redirect(url_for("dashboard"))

    connection = connect_db()
    previous_attempt = connection.execute(
        "SELECT id FROM attempts WHERE user_id = ? AND quiz_id = ?",
        (session["user_id"], quiz_id)
    ).fetchone()
    connection.close()
    if previous_attempt:
        flash("You have already attempted this quiz.", "error")
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        answers = []
        for index in range(len(quiz["questions"])):
            value = request.form.get(f"question_{index}")
            if value is None:
                flash("Please answer every question before submitting.", "error")
                return render_template("quiz.html", quiz=quiz)
            try:
                answer_number = int(value)
            except ValueError:
                flash("Invalid answer submitted.", "error")
                return render_template("quiz.html", quiz=quiz)
            if answer_number < 0 or answer_number >= len(quiz["questions"][index]["options"]):
                flash("Invalid answer submitted.", "error")
                return render_template("quiz.html", quiz=quiz)
            answers.append(answer_number)

        score, total_marks, percentage, grade = calculate_result(quiz, answers)
        connection = connect_db()
        try:
            connection.execute("""
                INSERT INTO attempts (user_id, quiz_id, score, total_marks, percentage, grade)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (session["user_id"], quiz_id, score, total_marks, percentage, grade))
            connection.commit()
        except sqlite3.IntegrityError:
            flash("This quiz has already been submitted.", "error")
            connection.close()
            return redirect(url_for("dashboard"))
        connection.close()
        return render_template(
            "result.html", quiz=quiz, score=score, total_marks=total_marks,
            percentage=round(percentage, 2), grade=grade
        )

    return render_template("quiz.html", quiz=quiz)

@app.route("/logout")
def logout():
    session.clear()
    flash("You have logged out successfully.", "success")
    return redirect(url_for("login"))

if __name__ == "__main__":
    initialize_database()
    app.run(debug=True)

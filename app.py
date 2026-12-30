import logging
import random
import secrets

import requests
from flask import Flask, jsonify, render_template, request
from question_bank import BUSINESS_QUESTIONS

app = Flask(__name__)

API_URL = "https://the-trivia-api.com/v2/questions"

# The topics that The Trivia API supports: its own name, and the name we show.
TOPICS = {
    "general_knowledge": "General Knowledge",
    "science": "Science",
    "history": "History",
    "geography": "Geography",
    "sport_and_leisure": "Sport & Leisure",
    "film_and_tv": "Film & TV",
    "music": "Music",
    "arts_and_literature": "Arts & Literature",
    "food_and_drink": "Food & Drink",
    "society_and_culture": "Society & Culture",
    "business": "Business",
}
DIFFICULTIES = ["easy", "medium", "hard"]
COUNTS = [5, 10, 15, 20, 25]
SECONDS_PER_QUESTION = 30

# Quizzes being played are kept in memory, so they are lost when the app restarts.
MAX_QUIZZES = 200
quizzes = {}


class QuizError(Exception):
    """A problem that we can explain to the player in plain English."""


@app.errorhandler(QuizError)
def show_quiz_error(error):
    return jsonify(error=str(error)), 400


@app.errorhandler(500)
def show_unexpected_error(error):
    logging.error("Unexpected problem: %s", error)
    return jsonify(error="Something went wrong. Please check the terminal for details."), 500


def fetch_questions(topics, difficulty, count):
    """Get fresh questions from The Trivia API, based on the player's choices."""
    filters = {"limit": count}
    if topics:
        filters["categories"] = ",".join(topics)
    if difficulty:
        filters["difficulties"] = difficulty

    try:
        response = requests.get(API_URL, params=filters, timeout=10)
        if response.status_code == 429:
            raise QuizError("Too many quizzes in a short time. Please wait a few seconds and try again.")
        response.raise_for_status()
        data = response.json()
    except requests.exceptions.Timeout:
        raise QuizError("The Trivia API took too long to reply. Please try again.")
    except requests.exceptions.ConnectionError:
        raise QuizError("Could not connect to The Trivia API. Please check your internet.")
    except (requests.exceptions.RequestException, ValueError):
        raise QuizError("The Trivia API has a problem right now. Please try again later.")

    questions = []
    for item in data if isinstance(data, list) else []:
        try:
            answer = item["correctAnswer"]
            options = [answer, *item["incorrectAnswers"]]
            random.shuffle(options)
            questions.append(
                {
                    "text": item["question"]["text"],
                    "topic": TOPICS.get(item["category"], "Other"),
                    "topic_id": item["category"],
                    "difficulty": item.get("difficulty") or "",
                    "options": options,
                    "answer": answer,
                }
            )
        except (KeyError, TypeError):
            continue  # Skip a question with missing details.

    if not questions:
        raise QuizError("No questions found for these choices. Please try other topics.")
    return questions

def business_questions(difficulty, count):
    """Pick random questions from our own question bank."""
    matching = [q for q in BUSINESS_QUESTIONS if not difficulty or q["difficulty"] == difficulty]
    questions = []
    for q in random.sample(matching, min(count, len(matching))):
        options = [q["answer"], *q["wrong_answers"]]
        random.shuffle(options)
        questions.append(
            {
                "text": q["question"],
                "topic": TOPICS["business"],
                "topic_id": "business",
                "difficulty": q["difficulty"],
                "options": options,
                "answer": q["answer"],
            }
        )
    if not questions:
        raise QuizError("No business questions found for this difficulty. Please try another one.")
    return questions


def choose_questions(topics, difficulty, count):
    """Decide where the questions come from: our own bank, The Trivia API, or both."""
    if "business" not in topics:
        return fetch_questions(topics, difficulty, count)

    other_topics = [t for t in topics if t != "business"]
    if not other_topics:
        return business_questions(difficulty, count)

    own = business_questions(difficulty, max(1, count // len(topics)))
    questions = own + fetch_questions(other_topics, difficulty, count - len(own))
    random.shuffle(questions)
    return questions





def current_question(quiz):
    """Return the question to show now, without giving away the answer."""
    number = len(quiz["results"])
    if number == len(quiz["questions"]):
        return None
    question = quiz["questions"][number]
    return {
        "number": number + 1,
        "text": question["text"],
        "topic": question["topic"],
        "difficulty": question["difficulty"],
        "options": question["options"],
    }


def make_report(quiz):
    """Build the final result: a score for each topic, and a review of each answer."""
    topics = {}
    for question, result in zip(quiz["questions"], quiz["results"]):
        topic = topics.setdefault(
            question["topic"], {"id": question["topic_id"], "name": question["topic"], "right": 0, "total": 0}
        )
        topic["total"] += 1
        topic["right"] += result["correct"]
    return {
        "topics": list(topics.values()),
        "review": [
            {"text": q["text"], "answer": q["answer"], "choice": r["choice"], "correct": r["correct"]}
            for q, r in zip(quiz["questions"], quiz["results"])
        ],
    }


@app.get("/")
def home():
    return render_template(
        "index.html",
        topics=TOPICS,
        difficulties=DIFFICULTIES,
        counts=COUNTS,
        seconds=SECONDS_PER_QUESTION,
    )


@app.post("/start")
def start():
    """Create a new quiz from the player's choices."""
    form = request.get_json()
    topics = [t for t in TOPICS if t in (form.get("topics") or [])]
    difficulty = form.get("difficulty") if form.get("difficulty") in DIFFICULTIES else None
    count = form.get("count") if form.get("count") in COUNTS else 10

    quiz = {"questions": choose_questions(topics, difficulty, count), "results": []}

    if len(quizzes) >= MAX_QUIZZES:
        quizzes.pop(next(iter(quizzes)))  # Remove the oldest quiz.
    quiz_id = secrets.token_urlsafe(16)
    quizzes[quiz_id] = quiz
    return jsonify(quiz_id=quiz_id, total=len(quiz["questions"]), question=current_question(quiz))


@app.post("/answer")
def answer():
    """Check one answer and send back the live score and the next question."""
    form = request.get_json()
    quiz = quizzes.get(form.get("quiz_id"))
    if not quiz:
        raise QuizError("This quiz has expired. Please start a new one.")
    if form.get("number") != len(quiz["results"]) + 1 or not current_question(quiz):
        raise QuizError("This question was already answered. Please start a new quiz.")

    question = quiz["questions"][len(quiz["results"])]
    choice = form.get("choice")  # Empty when the time ran out.
    correct = choice == question["answer"]
    quiz["results"].append({"choice": choice, "correct": correct})

    following = current_question(quiz)
    return jsonify(
        correct=correct,
        answer=question["answer"],
        score=sum(r["correct"] for r in quiz["results"]),
        question=following,
        report=None if following else make_report(quiz),
    )

app.json.sort_keys = False


@app.get("/api/questions")
def api_questions():
    """Our own API: share the business questions, filtered by topic or difficulty."""
    topic = request.args.get("topic", "").lower()
    difficulty = request.args.get("difficulty", "").lower()
    results = [
        q for q in BUSINESS_QUESTIONS
        if (not topic or q["topic"] == topic)
        and (not difficulty or q["difficulty"] == difficulty)
    ]
    return jsonify({"count": len(results), "questions": results})


@app.get("/api/questions/<int:question_id>")
def api_one_question(question_id):
    """Our own API: share one business question."""
    for q in BUSINESS_QUESTIONS:
        if q["id"] == question_id:
            return jsonify(q)
    return jsonify({"error": "Question not found"}), 404


if __name__ == "__main__":
    app.run(debug=False, port=5005)
import unittest
from unittest.mock import Mock, patch

import requests

import app as quiz_app

# Two made-up questions, so the tests don't need the internet.
SAMPLE = [
    {
        "category": "science",
        "difficulty": "easy",
        "question": {"text": f"Question {n}?"},
        "correctAnswer": "Right",
        "incorrectAnswers": ["Wrong 1", "Wrong 2", "Wrong 3"],
    }
    for n in (1, 2)
]


class QuizTests(unittest.TestCase):
    def setUp(self):
        self.browser = quiz_app.app.test_client()

    def start(self, data=SAMPLE, status=200, **choices):
        """Start a quiz with a pretend reply from The Trivia API."""
        reply = Mock(status_code=status)
        reply.json.return_value = data
        with patch("app.requests.get", return_value=reply) as self.api:
            return self.browser.post("/start", json=choices)

    def answer(self, quiz_id, number, choice):
        return self.browser.post(
            "/answer", json={"quiz_id": quiz_id, "number": number, "choice": choice}
        )

    def test_home_page_opens(self):
        self.assertEqual(self.browser.get("/").status_code, 200)

    def test_choices_are_sent_to_the_api(self):
        self.start(topics=["science", "music"], difficulty="hard", count=5)
        filters = self.api.call_args.kwargs["params"]
        self.assertEqual(
            filters, {"limit": 5, "categories": "science,music", "difficulties": "hard"}
        )

    def test_answer_is_not_revealed_early(self):
        question = self.start().json["question"]
        self.assertNotIn("answer", question)
        self.assertEqual(len(question["options"]), 4)

    def test_score_and_final_report(self):
        quiz_id = self.start().json["quiz_id"]
        first = self.answer(quiz_id, 1, "Right").json
        self.assertTrue(first["correct"])
        self.assertEqual(first["score"], 1)

        last = self.answer(quiz_id, 2, "Wrong 1").json
        self.assertFalse(last["correct"])
        self.assertEqual(last["score"], 1)
        self.assertEqual(last["report"]["topics"][0]["right"], 1)
        self.assertEqual(last["report"]["topics"][0]["total"], 2)

    def test_time_out_counts_as_wrong(self):
        quiz_id = self.start().json["quiz_id"]
        self.assertFalse(self.answer(quiz_id, 1, None).json["correct"])

    def test_same_question_cannot_be_answered_twice(self):
        quiz_id = self.start().json["quiz_id"]
        self.answer(quiz_id, 1, "Right")
        self.assertEqual(self.answer(quiz_id, 1, "Right").status_code, 400)

    def test_no_questions_found(self):
        self.assertIn("No questions found", self.start(data=[]).json["error"])

    def test_too_many_requests(self):
        self.assertIn("Too many quizzes", self.start(status=429).json["error"])

    def test_player_can_choose_25_questions(self):
        self.start(count=25)
        self.assertEqual(self.api.call_args.kwargs["params"]["limit"], 25)
           
    def test_no_internet(self):
        with patch("app.requests.get", side_effect=requests.exceptions.ConnectionError):
            reply = self.browser.post("/start", json={})
        self.assertIn("check your internet", reply.json["error"])


if __name__ == "__main__":
    unittest.main() 
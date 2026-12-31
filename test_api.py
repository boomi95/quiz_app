import copy
import os
import unittest
from unittest.mock import patch

import app as quiz_app

KEY = {"X-Api-Key": "test-key"}
NEW_QUESTION = {
    "topic": "finance",
    "difficulty": "easy",
    "question": "What does IPO stand for?",
    "answer": "Initial Public Offering",
    "wrong_answers": ["Wrong 1", "Wrong 2", "Wrong 3"],
}


class ApiTests(unittest.TestCase):
    def setUp(self):
        """Before each test: use a pretend key, and remember the questions."""
        self.browser = quiz_app.app.test_client()
        pretend_key = patch.dict(os.environ, {"QUIZ_API_KEY": "test-key"})
        pretend_key.start()
        self.addCleanup(pretend_key.stop)
        self.original = copy.deepcopy(quiz_app.BUSINESS_QUESTIONS)

    def tearDown(self):
        """After each test: put the original questions back."""
        quiz_app.BUSINESS_QUESTIONS[:] = self.original

    def test_read_all_questions(self):
        reply = self.browser.get("/api/questions")
        self.assertEqual(reply.status_code, 200)
        self.assertEqual(reply.json["count"], len(self.original))

    def test_filter_by_topic(self):
        questions = self.browser.get("/api/questions?topic=finance").json["questions"]
        self.assertTrue(questions)
        self.assertEqual({q["topic"] for q in questions}, {"finance"})

    def test_read_one_question(self):
        self.assertEqual(self.browser.get("/api/questions/1").json["id"], 1)

    def test_unknown_question(self):
        self.assertEqual(self.browser.get("/api/questions/9999").status_code, 404)

    def test_changes_need_the_right_key(self):
        for headers in ({}, {"X-Api-Key": "wrong"}):
            replies = [
                self.browser.post("/api/questions", json=NEW_QUESTION, headers=headers),
                self.browser.put("/api/questions/1", json=NEW_QUESTION, headers=headers),
                self.browser.delete("/api/questions/1", headers=headers),
            ]
            self.assertEqual([r.status_code for r in replies], [401, 401, 401])
        self.assertEqual(quiz_app.BUSINESS_QUESTIONS, self.original)

    def test_add_change_and_delete(self):
        added = self.browser.post("/api/questions", json=NEW_QUESTION, headers=KEY)
        self.assertEqual(added.status_code, 201)
        address = f"/api/questions/{added.json['id']}"

        harder = {**NEW_QUESTION, "difficulty": "hard"}
        self.assertEqual(self.browser.put(address, json=harder, headers=KEY).status_code, 200)
        self.assertEqual(self.browser.get(address).json["difficulty"], "hard")

        self.assertEqual(self.browser.delete(address, headers=KEY).status_code, 200)
        self.assertEqual(self.browser.get(address).status_code, 404)

    def test_incomplete_question_is_refused(self):
        bad = {**NEW_QUESTION, "answer": ""}
        reply = self.browser.post("/api/questions", json=bad, headers=KEY)
        self.assertEqual(reply.status_code, 400)

    def test_business_quiz_uses_our_questions(self):
        reply = self.browser.post("/start", json={"topics": ["business"], "count": 5})
        self.assertEqual(reply.json["question"]["topic"], "Business")


if __name__ == "__main__":
    unittest.main()
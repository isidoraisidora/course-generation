import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.main import app
from app.sources import SourceDocument, SourceRetrievalError


class CourseApiTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def test_health(self):
        response = self.client.get("/health")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})

    def test_homepage_and_assets_are_served(self):
        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertIn("Build your course", response.text)
        self.assertEqual(self.client.get("/styles.css").status_code, 200)
        self.assertEqual(self.client.get("/app.js").status_code, 200)
        library = self.client.get("/my-courses")
        self.assertEqual(library.status_code, 200)
        self.assertIn("My courses", library.text)
        self.assertEqual(self.client.get("/course-storage.js").status_code, 200)
        self.assertEqual(self.client.get("/my-courses.js").status_code, 200)

    @patch("app.main.generate_outline")
    @patch("app.main.fetch_sources")
    def test_create_course(self, fetch_sources, generate_outline):
        fetch_sources.return_value = [
            SourceDocument(
                provider="wikipedia",
                title="Stoicism",
                url="https://en.wikipedia.org/wiki/Stoicism",
                content="A school of Hellenistic philosophy.",
            )
        ]
        generate_outline.return_value = {
            "topic": "Stoic philosophy",
            "weekly_hours": 3,
            "level": "beginner",
            "sources": [
                {
                    "provider": "wikipedia",
                    "title": "Stoicism",
                    "url": "https://en.wikipedia.org/wiki/Stoicism",
                }
            ],
            "weeks": [
                {
                    "week_number": 1,
                    "theme": "Foundations and context",
                    "key_concepts": ["Origins", "Core terms", "Historical setting"],
                    "lesson_summary": (
                        "Study the historical origins and define the foundational "
                        "terms that shape Stoic philosophy."
                    ),
                    "learning_objectives": [
                        "Describe the historical origins",
                        "Explain foundational terms",
                    ],
                    "review_questions": [
                        "Where did Stoicism originate?",
                        "Which terms define its foundations?",
                    ],
                }
            ],
        }

        response = self.client.post(
            "/courses",
            json={
                "topic": "Stoic philosophy",
                "weeks": 1,
                "weekly_hours": 3,
                "level": "beginner",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["topic"], "Stoic philosophy")
        week = response.json()["weeks"][0]
        self.assertIn("lesson_summary", week)
        self.assertEqual(len(week["learning_objectives"]), 2)
        self.assertEqual(len(week["review_questions"]), 2)
        fetch_sources.assert_called_once_with("Stoic philosophy")
        generate_outline.assert_called_once()

    def test_rejects_invalid_request(self):
        response = self.client.post(
            "/courses",
            json={
                "topic": "",
                "weeks": 0,
                "weekly_hours": 0,
            },
        )

        self.assertEqual(response.status_code, 422)

    @patch("app.main.fetch_sources")
    def test_reports_source_failure_as_bad_gateway(self, fetch_sources):
        fetch_sources.side_effect = SourceRetrievalError("Wikipedia unavailable")

        response = self.client.post(
            "/courses",
            json={
                "topic": "Stoic philosophy",
                "weeks": 1,
                "weekly_hours": 3,
            },
        )

        self.assertEqual(response.status_code, 502)
        self.assertIn("Reference source unavailable", response.json()["detail"])


if __name__ == "__main__":
    unittest.main()

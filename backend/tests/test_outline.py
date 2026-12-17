import unittest
from unittest.mock import patch

from app.outline import generate_outline
from app.schemas import CourseRequest, OutlineDraft


class GenerateOutlineTests(unittest.TestCase):
    @patch("app.outline.generate_json")
    def test_builds_outline_from_validated_json(self, generate_json):
        generate_json.return_value = OutlineDraft.model_validate(
            {
                "weeks": [
                    {
                        "week_number": 1,
                        "theme": "Foundations and context",
                        "key_concepts": ["Origins", "Core terms", "Historical setting"],
                    },
                    {
                        "week_number": 2,
                        "theme": "Principles and practice",
                        "key_concepts": ["Virtue", "Judgment", "Daily practice"],
                    },
                ]
            }
        )
        request = CourseRequest(
            topic="Stoic philosophy",
            weeks=2,
            weekly_hours=3,
            level="beginner",
        )

        result = generate_outline(request)

        self.assertEqual(len(result.weeks), 2)
        self.assertEqual(result.topic, request.topic)
        generate_json.assert_called_once()

    @patch("app.outline.generate_json")
    def test_rejects_wrong_number_of_weeks(self, generate_json):
        generate_json.return_value = OutlineDraft.model_validate(
            {
                "weeks": [
                    {
                        "week_number": 1,
                        "theme": "Foundations and context",
                        "key_concepts": ["Origins", "Core terms", "Historical setting"],
                    }
                ]
            }
        )
        request = CourseRequest(
            topic="Stoic philosophy",
            weeks=2,
            weekly_hours=3,
            level="beginner",
        )

        with self.assertRaisesRegex(ValueError, "exactly 2 were requested"):
            generate_outline(request)


if __name__ == "__main__":
    unittest.main()

import unittest
from unittest.mock import patch

from app.outline import generate_outline
from app.schemas import CourseRequest, OutlineDraft
from app.sources import SourceDocument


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

    @patch("app.outline.generate_json")
    def test_uses_retrieved_material_and_returns_source_references(self, generate_json):
        generate_json.return_value = OutlineDraft.model_validate(
            {
                "weeks": [
                    {
                        "week_number": 1,
                        "theme": "Foundations and context",
                        "key_concepts": [
                            "Origins",
                            "Core terms",
                            "Historical setting",
                        ],
                    }
                ]
            }
        )
        request = CourseRequest(
            topic="Stoic philosophy",
            weeks=1,
            weekly_hours=3,
            level="beginner",
        )
        sources = [
            SourceDocument(
                provider="wikipedia",
                title="Stoicism",
                url="https://en.wikipedia.org/wiki/Stoicism",
                content="Stoicism is a school of Hellenistic philosophy.",
            ),
            SourceDocument(
                provider="gutenberg",
                title="The Enchiridion",
                url="https://www.gutenberg.org/ebooks/45109",
                content="Some things are in our control and others are not.",
            ),
        ]

        result = generate_outline(request, sources)

        prompt = generate_json.call_args.args[1]
        self.assertIn("Stoicism is a school of Hellenistic philosophy.", prompt)
        self.assertIn("Some things are in our control and others are not.", prompt)
        self.assertEqual(
            [source.provider for source in result.sources],
            ["wikipedia", "gutenberg"],
        )


if __name__ == "__main__":
    unittest.main()

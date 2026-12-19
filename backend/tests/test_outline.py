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
                    },
                    {
                        "week_number": 2,
                        "theme": "Principles and practice",
                        "key_concepts": ["Virtue", "Judgment", "Daily practice"],
                        "lesson_summary": (
                            "Explore Stoic principles and relate them to practical "
                            "choices in daily life."
                        ),
                        "learning_objectives": [
                            "Explain the role of virtue",
                            "Apply a Stoic principle to a daily choice",
                        ],
                        "review_questions": [
                            "How does virtue guide a decision?",
                            "What is one way to apply Stoic principles daily?",
                        ],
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
                        "lesson_summary": (
                            "Study the origins of Stoicism and use the sources to "
                            "understand its foundational ideas."
                        ),
                        "learning_objectives": [
                            "Describe the origins of Stoicism",
                            "Summarize a foundational Stoic idea",
                        ],
                        "review_questions": [
                            "What does the source say about Stoicism's origins?",
                            "Which foundational idea appears in the source?",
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
            SourceDocument(
                provider="arxiv",
                title="Stoicism and Decision Making",
                url="https://arxiv.org/abs/2501.01234",
                content="A study of decision making.",
            ),
        ]

        result = generate_outline(request, sources)

        prompt = generate_json.call_args.args[1]
        self.assertIn("Stoicism is a school of Hellenistic philosophy.", prompt)
        self.assertIn("Some things are in our control and others are not.", prompt)
        self.assertIn("A study of decision making.", prompt)
        instructions = generate_json.call_args.args[0]
        self.assertIn("lesson summary", instructions)
        self.assertIn("learning objectives", instructions)
        self.assertIn("review questions", instructions)
        self.assertEqual(
            [source.provider for source in result.sources],
            ["wikipedia", "gutenberg", "arxiv"],
        )
        self.assertEqual(len(result.weeks[0].learning_objectives), 2)
        self.assertEqual(len(result.weeks[0].review_questions), 2)


if __name__ == "__main__":
    unittest.main()

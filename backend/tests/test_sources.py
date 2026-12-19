import io
import json
import unittest
from unittest.mock import patch

from app.sources import (
    SourceRetrievalError,
    fetch_arxiv,
    fetch_gutenberg,
    fetch_sources,
    fetch_wikipedia,
)


def json_response(value):
    return io.BytesIO(json.dumps(value).encode("utf-8"))


class SourceRetrievalTests(unittest.TestCase):
    @patch("app.sources.urlopen")
    def test_fetches_wikipedia_extract_and_page_url(self, urlopen):
        urlopen.side_effect = [
            json_response({"pages": [{"key": "Stoicism"}]}),
            json_response(
                {
                    "title": "Stoicism",
                    "content_urls": {
                        "desktop": {
                            "page": "https://en.wikipedia.org/wiki/Stoicism",
                        }
                    },
                    "extract": "A school of Hellenistic philosophy.",
                }
            ),
        ]

        source = fetch_wikipedia("Stoic philosophy")

        self.assertEqual(source.provider, "wikipedia")
        self.assertEqual(source.title, "Stoicism")
        self.assertIn("Hellenistic philosophy", source.content)
        self.assertIn("wikipedia.org/wiki/Stoicism", source.url)

    @patch("app.sources.urlopen")
    def test_fetches_gutenberg_book_and_removes_boilerplate(self, urlopen):
        urlopen.side_effect = [
            io.BytesIO(
                b'<?xml version="1.0"?><feed xmlns="http://www.w3.org/2005/Atom">'
                b"<entry><id>https://www.gutenberg.org/ebooks/subjects/search.opds/"
                b"?query=stoic</id><title>Subjects</title></entry>"
                b"<entry><id>https://www.gutenberg.org/ebooks/45109.opds</id>"
                b"<title>The Enchiridion</title></entry></feed>"
            ),
            io.BytesIO(
                b"Header\n*** START OF THE PROJECT GUTENBERG EBOOK ***\n"
                b"Some things are in our control.\n"
                b"*** END OF THE PROJECT GUTENBERG EBOOK ***\nFooter"
            ),
        ]

        source = fetch_gutenberg("Stoic philosophy")

        self.assertEqual(source.provider, "gutenberg")
        self.assertEqual(source.title, "The Enchiridion")
        self.assertEqual(source.content, "Some things are in our control.")
        self.assertEqual(source.url, "https://www.gutenberg.org/ebooks/45109")

    @patch("app.sources.urlopen")
    def test_fetches_arxiv_paper_and_abstract(self, urlopen):
        urlopen.return_value = io.BytesIO(
            b'<?xml version="1.0"?><feed xmlns="http://www.w3.org/2005/Atom">'
            b"<entry><id>https://arxiv.org/abs/2501.01234</id>"
            b"<title>Kubernetes Scheduling Systems</title>"
            b"<summary>  A study of container orchestration.  </summary></entry>"
            b"</feed>"
        )

        source = fetch_arxiv("Kubernetes")

        self.assertEqual(source.provider, "arxiv")
        self.assertEqual(source.title, "Kubernetes Scheduling Systems")
        self.assertEqual(source.content, "A study of container orchestration.")
        self.assertEqual(source.url, "https://arxiv.org/abs/2501.01234")

    @patch("app.sources.urlopen")
    def test_requires_matching_wikipedia_page(self, urlopen):
        urlopen.return_value = json_response({"query": {"pages": []}})

        with self.assertRaisesRegex(SourceRetrievalError, "no matching pages"):
            fetch_wikipedia("no such topic")

    @patch("app.sources.urlopen")
    def test_fetches_all_usable_sources(self, urlopen):
        urlopen.side_effect = [
            json_response({"pages": [{"key": "Stoicism"}]}),
            json_response(
                {
                    "title": "Stoicism",
                    "content_urls": {
                        "desktop": {
                            "page": "https://en.wikipedia.org/wiki/Stoicism",
                        }
                    },
                    "extract": "A school of Hellenistic philosophy.",
                }
            ),
            io.BytesIO(
                b'<?xml version="1.0"?><feed xmlns="http://www.w3.org/2005/Atom">'
                b"<entry><id>https://www.gutenberg.org/ebooks/45109.opds</id>"
                b"<title>The Enchiridion</title></entry></feed>"
            ),
            io.BytesIO(b"Some things are in our control."),
            io.BytesIO(
                b'<?xml version="1.0"?><feed xmlns="http://www.w3.org/2005/Atom">'
                b"<entry><id>https://arxiv.org/abs/2501.01234</id>"
                b"<title>Stoicism and Decision Making</title>"
                b"<summary>A study of decision making.</summary></entry></feed>"
            ),
        ]

        sources = fetch_sources("Stoic philosophy")

        self.assertEqual(
            [source.provider for source in sources],
            ["wikipedia", "gutenberg", "arxiv"],
        )

    @patch("app.sources.urlopen")
    def test_uses_wikipedia_when_gutenberg_has_no_usable_books(self, urlopen):
        urlopen.side_effect = [
            json_response({"pages": [{"key": "Kubernetes"}]}),
            json_response(
                {
                    "title": "Kubernetes",
                    "content_urls": {
                        "desktop": {
                            "page": "https://en.wikipedia.org/wiki/Kubernetes",
                        }
                    },
                    "extract": "Kubernetes is an open-source container orchestration system.",
                }
            ),
            io.BytesIO(
                b'<?xml version="1.0"?><feed xmlns="http://www.w3.org/2005/Atom">'
                b"<entry><id>invalid identifier</id><title>Unusable result</title></entry>"
                b"</feed>"
            ),
            io.BytesIO(
                b'<?xml version="1.0"?><feed xmlns="http://www.w3.org/2005/Atom"/>'
            ),
        ]

        sources = fetch_sources("Kubernetes")

        self.assertEqual([source.provider for source in sources], ["wikipedia"])
        self.assertEqual(sources[0].title, "Kubernetes")

    @patch("app.sources.urlopen")
    def test_uses_arxiv_when_wikipedia_and_gutenberg_have_no_results(self, urlopen):
        urlopen.side_effect = [
            json_response({"pages": []}),
            io.BytesIO(
                b'<?xml version="1.0"?><feed xmlns="http://www.w3.org/2005/Atom"/>'
            ),
            io.BytesIO(
                b'<?xml version="1.0"?><feed xmlns="http://www.w3.org/2005/Atom">'
                b"<entry><id>https://arxiv.org/abs/2501.01234</id>"
                b"<title>Kubernetes Scheduling Systems</title>"
                b"<summary>A study of container orchestration.</summary></entry></feed>"
            ),
        ]

        sources = fetch_sources("Kubernetes")

        self.assertEqual([source.provider for source in sources], ["arxiv"])


if __name__ == "__main__":
    unittest.main()

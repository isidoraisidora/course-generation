import json
import re
from typing import Literal
from xml.etree import ElementTree
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen

from pydantic import BaseModel, ConfigDict

SOURCE_TIMEOUT_SECONDS = 20
MAX_SOURCE_CHARACTERS = 12_000
USER_AGENT = "CourseBuilder/1.0 (educational course generation)"


class SourceDocument(BaseModel):
    model_config = ConfigDict(extra="forbid")

    provider: Literal["wikipedia", "gutenberg", "arxiv"]
    title: str
    url: str
    content: str


class SourceRetrievalError(RuntimeError):
    pass


def _read_url(url: str, provider: str) -> bytes:
    request = Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urlopen(request, timeout=SOURCE_TIMEOUT_SECONDS) as response:
            return response.read()
    except (HTTPError, URLError, TimeoutError, OSError) as error:
        raise SourceRetrievalError(f"{provider} request failed: {error}") from error


def _read_json(url: str, provider: str) -> dict:
    try:
        value = json.loads(_read_url(url, provider))
    except (json.JSONDecodeError, UnicodeDecodeError) as error:
        raise SourceRetrievalError(
            f"{provider} returned an invalid JSON response."
        ) from error
    if not isinstance(value, dict):
        raise SourceRetrievalError(f"{provider} returned an invalid response.")
    return value


def fetch_wikipedia(topic: str) -> SourceDocument:
    search_url = (
        "https://en.wikipedia.org/w/rest.php/v1/search/page?"
        f"{urlencode({'q': topic, 'limit': 1})}"
    )
    response = _read_json(search_url, "Wikipedia")
    api_error = response.get("error")
    if isinstance(api_error, dict):
        code = api_error.get("code", "unknown")
        message = api_error.get("info", "unspecified API error")
        raise SourceRetrievalError(f"Wikipedia API error {code}: {message}")
    pages = response.get("pages")
    if not isinstance(pages, list) or not pages:
        raise SourceRetrievalError(
            f"Wikipedia returned no matching pages for {topic!r}."
        )

    result = pages[0]
    key = result.get("key") if isinstance(result, dict) else None
    if not isinstance(key, str) or not key:
        raise SourceRetrievalError("Wikipedia returned an invalid search result.")
    summary_url = (
        "https://en.wikipedia.org/api/rest_v1/page/summary/"
        f"{quote(key, safe='')}"
    )
    page = _read_json(summary_url, "Wikipedia")
    title = page.get("title")
    content = page.get("extract")
    if not isinstance(title, str) or not isinstance(content, str) or not content.strip():
        raise SourceRetrievalError("Wikipedia returned a page without usable text.")

    content_urls = page.get("content_urls")
    desktop = content_urls.get("desktop") if isinstance(content_urls, dict) else None
    url = desktop.get("page") if isinstance(desktop, dict) else None
    if not isinstance(url, str):
        url = f"https://en.wikipedia.org/wiki/{quote(title.replace(' ', '_'))}"
    return SourceDocument(
        provider="wikipedia",
        title=title,
        url=url,
        content=content[:MAX_SOURCE_CHARACTERS],
    )


def _gutenberg_text(text: str) -> str:
    text = re.sub(
        r"\A.*?\*\*\*\s*START OF (?:THE|THIS) PROJECT GUTENBERG EBOOK.*?\*\*\*",
        "",
        text,
        count=1,
        flags=re.IGNORECASE | re.DOTALL,
    )
    text = re.sub(
        r"\*\*\*\s*END OF (?:THE|THIS) PROJECT GUTENBERG EBOOK.*",
        "",
        text,
        count=1,
        flags=re.IGNORECASE | re.DOTALL,
    )
    return text.strip()[:MAX_SOURCE_CHARACTERS]


def fetch_gutenberg(topic: str) -> SourceDocument:
    search_url = (
        f"https://www.gutenberg.org/ebooks/search.opds/?{urlencode({'query': topic})}"
    )
    try:
        catalog = ElementTree.fromstring(_read_url(search_url, "Project Gutenberg"))
    except ElementTree.ParseError as error:
        raise SourceRetrievalError(
            "Project Gutenberg returned an invalid catalog response."
        ) from error

    atom = "{http://www.w3.org/2005/Atom}"
    entries = catalog.findall(f"{atom}entry")
    if not entries:
        raise SourceRetrievalError(
            f"Project Gutenberg returned no matching books for {topic!r}."
        )

    book_details = None
    for entry in entries:
        title_element = entry.find(f"{atom}title")
        identifier_element = entry.find(f"{atom}id")
        title = (
            title_element.text.strip()
            if title_element is not None and title_element.text
            else ""
        )
        identifier = (
            identifier_element.text.strip()
            if identifier_element is not None and identifier_element.text
            else ""
        )
        match = re.fullmatch(
            r"https://www\.gutenberg\.org/ebooks/(\d+)(?:\.opds)?",
            identifier,
        )
        if title and match is not None:
            book_details = (title, match.group(1))
            break
    if book_details is None:
        raise SourceRetrievalError(
            "Project Gutenberg returned no usable book entries."
        )

    title, book_id = book_details
    download_url = f"https://www.gutenberg.org/ebooks/{book_id}.txt.utf-8"
    try:
        text = _read_url(download_url, "Project Gutenberg").decode("utf-8")
    except UnicodeDecodeError as error:
        raise SourceRetrievalError(
            "Project Gutenberg returned text that is not valid UTF-8."
        ) from error
    content = _gutenberg_text(text)
    if not content:
        raise SourceRetrievalError(
            "Project Gutenberg returned a book without usable text."
        )

    return SourceDocument(
        provider="gutenberg",
        title=title,
        url=f"https://www.gutenberg.org/ebooks/{book_id}",
        content=content,
    )


def fetch_arxiv(topic: str) -> SourceDocument:
    query = urlencode(
        {
            "search_query": f"all:{topic}",
            "start": 0,
            "max_results": 1,
            "sortBy": "relevance",
        }
    )
    search_url = f"https://export.arxiv.org/api/query?{query}"
    try:
        feed = ElementTree.fromstring(_read_url(search_url, "arXiv"))
    except ElementTree.ParseError as error:
        raise SourceRetrievalError("arXiv returned an invalid search response.") from error

    atom = "{http://www.w3.org/2005/Atom}"
    for entry in feed.findall(f"{atom}entry"):
        title = entry.findtext(f"{atom}title")
        url = entry.findtext(f"{atom}id")
        abstract = entry.findtext(f"{atom}summary")
        if (
            isinstance(title, str)
            and title.strip()
            and isinstance(url, str)
            and url.strip()
            and isinstance(abstract, str)
            and abstract.strip()
        ):
            return SourceDocument(
                provider="arxiv",
                title=" ".join(title.split()),
                url=url.strip(),
                content=" ".join(abstract.split())[:MAX_SOURCE_CHARACTERS],
            )

    raise SourceRetrievalError(
        f"arXiv returned no usable papers for {topic!r}."
    )


def fetch_sources(topic: str) -> list[SourceDocument]:
    sources: list[SourceDocument] = []
    errors: list[str] = []
    for fetch_source in (fetch_wikipedia, fetch_gutenberg, fetch_arxiv):
        try:
            sources.append(fetch_source(topic))
        except SourceRetrievalError as error:
            errors.append(str(error))

    if not sources:
        raise SourceRetrievalError(
            "No reference sources returned usable content. " + " ".join(errors)
        )
    return sources

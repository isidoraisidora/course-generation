import argparse
import json

from pydantic import ValidationError

from app.outline import generate_outline
from app.schemas import CourseRequest
from app.sources import SourceRetrievalError, fetch_sources


def positive_int(value: str) -> int:
    try:
        number = int(value)
    except ValueError as error:
        raise argparse.ArgumentTypeError("must be an integer") from error
    if number < 1:
        raise argparse.ArgumentTypeError("must be greater than zero")
    return number


def positive_float(value: str) -> float:
    try:
        number = float(value)
    except ValueError as error:
        raise argparse.ArgumentTypeError("must be a number") from error
    if number <= 0:
        raise argparse.ArgumentTypeError("must be greater than zero")
    return number


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Generate a validated week-by-week study course outline."
    )
    parser.add_argument("--topic", required=True, help="Subject the course should cover")
    parser.add_argument("--weeks", required=True, type=positive_int)
    parser.add_argument("--hours", required=True, type=positive_float, dest="weekly_hours")
    parser.add_argument(
        "--level",
        choices=("beginner", "intermediate", "advanced"),
        default="beginner",
    )
    args = parser.parse_args()

    try:
        request = CourseRequest(
            topic=args.topic,
            weeks=args.weeks,
            weekly_hours=args.weekly_hours,
            level=args.level,
        )
        sources = fetch_sources(request.topic)
        outline = generate_outline(request, sources)
    except ValidationError as error:
        parser.error(str(error))
    except SourceRetrievalError as error:
        parser.error(str(error))

    print(json.dumps(outline.model_dump(), indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

from app.llm import generate_json
from app.schemas import CourseOutline, CourseRequest, OutlineDraft

SYSTEM_PROMPT = """\
Design a practical course outline. Build from foundations toward application.
Match difficulty to the learner's level and available study time. Return JSON
only, with exactly the requested number of sequentially numbered weeks. Each
week needs a clear theme and 3-5 specific key concepts. Include no resources
or URLs.

Example:
{"weeks":[{"week_number":1,"theme":"Foundations and context","key_concepts":["Origins","Core terms","Historical setting"]}]}
"""


def generate_outline(request: CourseRequest) -> CourseOutline:
    user_prompt = (
        f"Topic: {request.topic}\n"
        f"Weeks: {request.weeks}\n"
        f"Hours per week: {request.weekly_hours:g}\n"
        f"Level: {request.level}\n"
        "Make the themes build on one another. Prioritize useful foundations."
    )
    draft = generate_json(
        SYSTEM_PROMPT,
        user_prompt,
        OutlineDraft,
    )
    if len(draft.weeks) != request.weeks:
        raise ValueError(
            f"The model returned {len(draft.weeks)} weeks; "
            f"exactly {request.weeks} were requested."
        )

    return CourseOutline(
        topic=request.topic,
        weeks=draft.weeks,
        weekly_hours=request.weekly_hours,
        level=request.level,
    )

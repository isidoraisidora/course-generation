from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from app.outline import generate_outline
from app.schemas import CourseOutline, CourseRequest
from app.sources import SourceRetrievalError, fetch_sources

FRONTEND_DIR = Path(__file__).resolve().parents[2] / "frontend"


app = FastAPI(
    title="Course Builder API",
    version="1.0.0",
)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/my-courses", include_in_schema=False)
def my_courses_page() -> FileResponse:
    return FileResponse(FRONTEND_DIR / "my-courses.html")


@app.post("/courses", response_model=CourseOutline)
def create_course(request: CourseRequest) -> CourseOutline:
    try:
        sources = fetch_sources(request.topic)
        return generate_outline(request, sources)
    except SourceRetrievalError as error:
        raise HTTPException(
            status_code=502,
            detail=f"Reference source unavailable: {error}",
        ) from error
    except ValueError as error:
        raise HTTPException(
            status_code=502,
            detail=f"Course generation failed: {error}",
        ) from error


app.mount(
    "/",
    StaticFiles(directory=FRONTEND_DIR, html=True),
    name="web",
)

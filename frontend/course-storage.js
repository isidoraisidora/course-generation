export const SAVED_COURSES_KEY = "course-builder:saved-courses:v1";

function isCourse(course) {
  return (
    course &&
    typeof course.topic === "string" &&
    typeof course.weekly_hours === "number" &&
    typeof course.level === "string" &&
    Array.isArray(course.weeks) &&
    course.weeks.every(
      (week) =>
        week &&
        typeof week.week_number === "number" &&
        typeof week.theme === "string" &&
        typeof week.lesson_summary === "string" &&
        Array.isArray(week.learning_objectives) &&
        week.learning_objectives.every((item) => typeof item === "string") &&
        Array.isArray(week.key_concepts) &&
        week.key_concepts.every((item) => typeof item === "string") &&
        Array.isArray(week.review_questions) &&
        week.review_questions.every((item) => typeof item === "string"),
    ) &&
    Array.isArray(course.sources) &&
    course.sources.every(
      (source) =>
        source &&
        typeof source.title === "string" &&
        typeof source.provider === "string" &&
        typeof source.url === "string",
    )
  );
}

function isSavedCourse(record) {
  return (
    record &&
    typeof record.id === "string" &&
    typeof record.saved_at === "string" &&
    isCourse(record.course)
  );
}

export function readSavedCourses() {
  const serialized = localStorage.getItem(SAVED_COURSES_KEY);
  if (serialized === null) {
    return [];
  }

  const records = JSON.parse(serialized);
  if (!Array.isArray(records) || !records.every(isSavedCourse)) {
    throw new Error("Saved course data has an unexpected format.");
  }
  return records;
}

export function writeSavedCourses(records) {
  localStorage.setItem(SAVED_COURSES_KEY, JSON.stringify(records));
}

export function findSavedCourse(course, savedCourses) {
  const serialized = JSON.stringify(course);
  return savedCourses.find((record) => JSON.stringify(record.course) === serialized);
}

export function formatSavedDate(value) {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) {
    return "Saved date unavailable";
  }
  return `Saved ${new Intl.DateTimeFormat(undefined, { dateStyle: "medium" }).format(date)}`;
}

import {
  formatSavedDate,
  readSavedCourses,
  writeSavedCourses,
} from "./course-storage.js";

const courseList = document.querySelector("#saved-course-list");
const statusMessage = document.querySelector("#library-status");

let savedCourses = [];
let storageReadError = null;

function createElement(tag, className, text) {
  const element = document.createElement(tag);
  if (className) {
    element.className = className;
  }
  if (text !== undefined) {
    element.textContent = text;
  }
  return element;
}

function reportStatus(message, isError = false) {
  statusMessage.className = isError ? "library-status error" : "library-status";
  statusMessage.textContent = message;
}

function createCourseCard(record) {
  const card = createElement("article", "saved-course-card");
  const details = createElement("div", "saved-course-details");
  const weekUnit = record.course.weeks.length === 1 ? "week" : "weeks";
  details.append(
    createElement("h2", "saved-course-title", record.course.topic),
    createElement(
      "p",
      "saved-course-meta",
      `${record.course.weeks.length} ${weekUnit} · ${record.course.level} · ${formatSavedDate(record.saved_at)}`,
    ),
  );

  const actions = createElement("div", "saved-course-actions");
  const openLink = createElement("a", "saved-course-open", "Open course");
  openLink.href = `/?saved=${encodeURIComponent(record.id)}`;

  const removeButton = createElement("button", "saved-course-remove", "Remove");
  removeButton.type = "button";
  removeButton.addEventListener("click", () => removeCourse(record));

  actions.append(openLink, removeButton);
  card.append(details, actions);
  return card;
}

function renderCourseList() {
  courseList.replaceChildren();

  if (storageReadError) {
    reportStatus(
      `Could not load saved courses from this browser: ${storageReadError.message}`,
      true,
    );
    courseList.append(
      createElement(
        "p",
        "saved-course-empty",
        "Your saved courses could not be loaded from this browser.",
      ),
    );
    return;
  }

  if (savedCourses.length === 0) {
    const emptyState = createElement("div", "saved-course-empty");
    emptyState.append(
      createElement("h2", "", "Your library is ready when you are."),
      createElement("p", "", "Save a generated course here to find it again later."),
    );
    const createLink = createElement("a", "empty-course-cta", "Build your first course");
    createLink.href = "/";
    emptyState.append(createLink);
    courseList.append(emptyState);
    return;
  }

  for (const record of savedCourses) {
    courseList.append(createCourseCard(record));
  }
}

function removeCourse(record) {
  if (!window.confirm(`Remove "${record.course.topic}" from My Courses?`)) {
    return;
  }

  const updatedCourses = savedCourses.filter((course) => course.id !== record.id);
  try {
    writeSavedCourses(updatedCourses);
  } catch {
    reportStatus(
      "Could not remove this course. Browser storage may be disabled or unavailable.",
      true,
    );
    return;
  }

  savedCourses = updatedCourses;
  reportStatus("Course removed from My Courses.");
  renderCourseList();
}

try {
  savedCourses = readSavedCourses();
} catch (error) {
  storageReadError = error;
}
renderCourseList();

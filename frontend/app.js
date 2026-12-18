import {
  findSavedCourse,
  readSavedCourses,
  writeSavedCourses,
} from "./course-storage.js";

const form = document.querySelector("#course-form");
const submitButton = document.querySelector("#submit-button");
const output = document.querySelector("#course-output");
const statusMessage = document.querySelector("#request-status");
const courseContent = document.querySelector("#course-content");
const savedCourseCount = document.querySelector("#my-course-count");

let savedCourses = [];
let storageReadError = null;
let activeCourse = null;
let activeSavedCourseId = null;
let saveCourseButton = null;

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

function createList(items, ordered) {
  const list = document.createElement(ordered ? "ol" : "ul");
  for (const item of items) {
    list.append(createElement("li", "", item));
  }
  return list;
}

function persistSavedCourses(records) {
  try {
    writeSavedCourses(records);
    return true;
  } catch {
    reportCourseStatus(
      "Could not save changes in this browser. Storage may be disabled or full.",
      true,
    );
    return false;
  }
}

function reportCourseStatus(message, isError = false) {
  statusMessage.className = isError ? "request-status error" : "request-status";
  statusMessage.textContent = message;
}

function updateSavedCourseCount() {
  savedCourseCount.textContent = storageReadError ? "!" : String(savedCourses.length);
}

function updateSaveButton() {
  if (!saveCourseButton || !activeCourse) {
    return;
  }
  if (storageReadError) {
    saveCourseButton.disabled = true;
    saveCourseButton.textContent = "Storage unavailable";
    return;
  }

  const savedRecord =
    savedCourses.find((record) => record.id === activeSavedCourseId) ||
    findSavedCourse(activeCourse, savedCourses);
  activeSavedCourseId = savedRecord ? savedRecord.id : null;
  saveCourseButton.disabled = Boolean(savedRecord);
  saveCourseButton.textContent = savedRecord
    ? "Saved to My Courses"
    : "Save to My Courses";
}

function saveActiveCourse() {
  if (!activeCourse) {
    return;
  }
  if (storageReadError) {
    reportCourseStatus(
      "Saved courses could not be loaded, so this course was not saved.",
      true,
    );
    return;
  }

  const existing = findSavedCourse(activeCourse, savedCourses);
  if (existing) {
    activeSavedCourseId = existing.id;
    updateSaveButton();
    reportCourseStatus("This course is already in My Courses.");
    return;
  }

  let record;
  try {
    record = {
      id: crypto.randomUUID(),
      saved_at: new Date().toISOString(),
      course: activeCourse,
    };
  } catch {
    reportCourseStatus("This browser could not create a saved course.", true);
    return;
  }

  const updatedCourses = [record, ...savedCourses];
  if (!persistSavedCourses(updatedCourses)) {
    return;
  }
  savedCourses = updatedCourses;
  activeSavedCourseId = record.id;
  updateSavedCourseCount();
  updateSaveButton();
  reportCourseStatus("Course saved in this browser.");
}

function renderWeek(week) {
  const card = createElement("article", "week-card");
  card.append(createElement("p", "week-label", `WEEK ${week.week_number}`));
  card.append(createElement("h3", "week-title", week.theme));
  card.append(createElement("p", "lesson-summary", week.lesson_summary));

  const details = createElement("div", "week-details");
  const objectives = createElement("section");
  objectives.append(createElement("h4", "", "Learning objectives"));
  objectives.append(createList(week.learning_objectives, true));

  const concepts = createElement("section");
  concepts.append(createElement("h4", "", "Key concepts"));
  const conceptList = createElement("div", "concept-list");
  for (const concept of week.key_concepts) {
    conceptList.append(createElement("span", "concept-chip", concept));
  }
  concepts.append(conceptList);

  const questions = createElement("section");
  questions.append(createElement("h4", "", "Review questions"));
  questions.append(createList(week.review_questions, true));

  details.append(objectives, concepts, questions);
  card.append(details);
  return card;
}

function renderSources(sources) {
  const card = createElement("section", "sources-card");
  const heading = createElement("div", "sources-heading");
  heading.append(createElement("h3", "", "Explore the sources"));
  heading.append(createElement("span", "", "References used to shape your course"));
  card.append(heading);

  const list = createElement("div", "source-list");
  for (const source of sources) {
    const url = new URL(source.url);
    const link = createElement("a", "source-link");
    link.href = url.protocol === "https:" ? url.href : "#";
    if (url.protocol === "https:") {
      link.target = "_blank";
      link.rel = "noopener noreferrer";
    } else {
      link.addEventListener("click", (event) => event.preventDefault());
    }
    link.append(
      createElement("span", "source-name", source.title),
      createElement("span", "source-provider", source.provider),
    );
    list.append(link);
  }
  card.append(list);
  return card;
}

function renderCourse(course, savedCourseId = null) {
  activeCourse = course;
  activeSavedCourseId = savedCourseId;
  const header = createElement("div", "course-header");
  const titleGroup = document.createElement("div");
  const weekUnit = course.weeks.length === 1 ? "week" : "weeks";
  titleGroup.append(
    createElement("p", "eyebrow", "YOUR COURSE IS READY"),
    createElement("h2", "course-title", course.topic),
  );
  const meta = createElement(
    "span",
    "course-meta",
    `${course.weeks.length} ${weekUnit} · ${course.weekly_hours} hrs / week · ${course.level}`,
  );
  const actions = createElement("div", "course-actions");
  saveCourseButton = createElement("button", "save-course-button");
  saveCourseButton.type = "button";
  saveCourseButton.addEventListener("click", saveActiveCourse);
  actions.append(meta, saveCourseButton);
  header.append(titleGroup, actions);
  updateSaveButton();

  const weeks = createElement("div", "week-list");
  for (const week of course.weeks) {
    weeks.append(renderWeek(week));
  }

  courseContent.replaceChildren(header, weeks);
  if (course.sources.length) {
    courseContent.append(renderSources(course.sources));
  }
}

function errorMessage(detail) {
  if (typeof detail === "string") {
    return detail;
  }
  if (Array.isArray(detail)) {
    return detail.map((item) => item.msg || "Invalid input").join(" ");
  }
  return "The course could not be generated. Please try again.";
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  output.hidden = false;
  statusMessage.className = "request-status";
  statusMessage.textContent = "Finding references and building your course…";
  courseContent.replaceChildren();
  submitButton.disabled = true;

  const formData = new FormData(form);
  const payload = {
    topic: formData.get("topic").trim(),
    weeks: Number(formData.get("weeks")),
    weekly_hours: Number(formData.get("weekly_hours")),
    level: formData.get("level"),
  };

  try {
    const response = await fetch("/courses", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const course = await response.json();
    if (!response.ok) {
      throw new Error(errorMessage(course.detail));
    }

    statusMessage.textContent = "";
    renderCourse(course);
    output.scrollIntoView({ behavior: "smooth", block: "start" });
  } catch (error) {
    statusMessage.className = "request-status error";
    statusMessage.textContent = error.message || "Unable to reach the course service.";
  } finally {
    submitButton.disabled = false;
  }
});

function restoreSavedCourseFromUrl() {
  const savedCourseId = new URLSearchParams(location.search).get("saved");
  if (!savedCourseId) {
    return;
  }

  output.hidden = false;
  if (storageReadError) {
    reportCourseStatus(
      `Could not load this saved course from browser storage: ${storageReadError.message}`,
      true,
    );
    return;
  }

  const record = savedCourses.find((course) => course.id === savedCourseId);
  if (!record) {
    reportCourseStatus(
      "This saved course could not be found in this browser. It may have been removed.",
      true,
    );
    return;
  }

  renderCourse(record.course, record.id);
  output.scrollIntoView({ behavior: "smooth", block: "start" });
}

try {
  savedCourses = readSavedCourses();
} catch (error) {
  storageReadError = error;
}
updateSavedCourseCount();
restoreSavedCourseFromUrl();

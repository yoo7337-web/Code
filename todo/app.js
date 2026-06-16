/* 매일 누적 To-Do
 * - 캘린더에서 날짜를 선택하면 우측 분할 화면에서 해당 날짜의 할 일을 관리
 * - 데이터는 날짜(YYYY-MM-DD)별로 localStorage에 누적 저장
 */

const STORAGE_KEY = "daily-todos";

/** 전체 데이터: { "2026-06-16": [{id, text, done}, ...], ... } */
let store = loadStore();

/** 현재 캘린더가 보여주는 연/월 */
const view = { year: 0, month: 0 };

/** 현재 선택된 날짜 키 (YYYY-MM-DD) 또는 null */
let selectedKey = null;

/* ---------- 저장소 ---------- */
function loadStore() {
  try {
    return JSON.parse(localStorage.getItem(STORAGE_KEY)) || {};
  } catch {
    return {};
  }
}
function saveStore() {
  localStorage.setItem(STORAGE_KEY, JSON.stringify(store));
}

/* ---------- 날짜 유틸 ---------- */
function dateKey(year, month, day) {
  const m = String(month + 1).padStart(2, "0");
  const d = String(day).padStart(2, "0");
  return `${year}-${m}-${d}`;
}
function todayKey() {
  const now = new Date();
  return dateKey(now.getFullYear(), now.getMonth(), now.getDate());
}
function formatLabel(key) {
  const [y, m, d] = key.split("-").map(Number);
  const wd = ["일", "월", "화", "수", "목", "금", "토"][
    new Date(y, m - 1, d).getDay()
  ];
  return `${y}년 ${m}월 ${d}일 (${wd})`;
}

/* ---------- 캘린더 렌더 ---------- */
const monthLabel = document.getElementById("monthLabel");
const calendarGrid = document.getElementById("calendarGrid");

function renderCalendar() {
  const { year, month } = view;
  monthLabel.textContent = `${year}년 ${month + 1}월`;
  calendarGrid.innerHTML = "";

  const firstDay = new Date(year, month, 1).getDay();
  const daysInMonth = new Date(year, month + 1, 0).getDate();
  const tKey = todayKey();

  // 앞쪽 빈 칸
  for (let i = 0; i < firstDay; i++) {
    const empty = document.createElement("div");
    empty.className = "day-cell empty";
    calendarGrid.appendChild(empty);
  }

  for (let day = 1; day <= daysInMonth; day++) {
    const key = dateKey(year, month, day);
    const weekday = new Date(year, month, day).getDay();

    const cell = document.createElement("button");
    cell.type = "button";
    cell.className = "day-cell";
    if (weekday === 0) cell.classList.add("sun");
    if (weekday === 6) cell.classList.add("sat");
    if (key === tKey) cell.classList.add("today");
    if (key === selectedKey) cell.classList.add("selected");

    cell.innerHTML = `<span>${day}</span>`;

    const todos = store[key] || [];
    if (todos.length > 0) {
      const allDone = todos.every((t) => t.done);
      const badge = document.createElement("div");
      badge.className = "day-badge";
      badge.innerHTML = `
        <span class="dot ${allDone ? "all-done" : ""}"></span>
        <span class="count-label">${todos.filter((t) => t.done).length}/${todos.length}</span>`;
      cell.appendChild(badge);
    }

    cell.addEventListener("click", () => selectDate(key));
    calendarGrid.appendChild(cell);
  }
}

/* ---------- 날짜 선택 ---------- */
function selectDate(key) {
  selectedKey = key;
  renderCalendar();
  renderTodos();
}

/* ---------- To-Do 렌더 ---------- */
const selectedDateLabel = document.getElementById("selectedDateLabel");
const todoList = document.getElementById("todoList");
const emptyMsg = document.getElementById("emptyMsg");
const todoInput = document.getElementById("todoInput");
const progressWrap = document.getElementById("progressWrap");
const progressFill = document.getElementById("progressFill");
const progressText = document.getElementById("progressText");

function renderTodos() {
  todoList.innerHTML = "";

  if (!selectedKey) {
    selectedDateLabel.textContent = "날짜를 선택하세요";
    emptyMsg.hidden = true;
    progressWrap.hidden = true;
    todoInput.disabled = true;
    return;
  }

  selectedDateLabel.textContent = formatLabel(selectedKey);
  todoInput.disabled = false;

  const todos = store[selectedKey] || [];

  if (todos.length === 0) {
    emptyMsg.hidden = false;
    progressWrap.hidden = true;
    return;
  }
  emptyMsg.hidden = true;

  todos.forEach((todo) => {
    const li = document.createElement("li");
    li.className = "todo-item" + (todo.done ? " done" : "");

    const cb = document.createElement("input");
    cb.type = "checkbox";
    cb.checked = todo.done;
    cb.addEventListener("change", () => toggleTodo(todo.id));

    const span = document.createElement("span");
    span.className = "todo-text";
    span.textContent = todo.text;

    const del = document.createElement("button");
    del.className = "del-btn";
    del.textContent = "✕";
    del.title = "삭제";
    del.addEventListener("click", () => deleteTodo(todo.id));

    li.append(cb, span, del);
    todoList.appendChild(li);
  });

  // 진행률
  const doneCount = todos.filter((t) => t.done).length;
  const pct = Math.round((doneCount / todos.length) * 100);
  progressWrap.hidden = false;
  progressFill.style.width = pct + "%";
  progressText.textContent = `${doneCount}/${todos.length} 완료 (${pct}%)`;
}

/* ---------- To-Do 조작 ---------- */
function addTodo(text) {
  if (!selectedKey || !text.trim()) return;
  if (!store[selectedKey]) store[selectedKey] = [];
  store[selectedKey].push({
    id: Date.now() + "-" + Math.random().toString(36).slice(2, 7),
    text: text.trim(),
    done: false,
  });
  saveStore();
  renderTodos();
  renderCalendar();
}

function toggleTodo(id) {
  const todos = store[selectedKey] || [];
  const t = todos.find((x) => x.id === id);
  if (t) t.done = !t.done;
  saveStore();
  renderTodos();
  renderCalendar();
}

function deleteTodo(id) {
  store[selectedKey] = (store[selectedKey] || []).filter((x) => x.id !== id);
  if (store[selectedKey].length === 0) delete store[selectedKey];
  saveStore();
  renderTodos();
  renderCalendar();
}

/* ---------- 이벤트 바인딩 ---------- */
document.getElementById("prevMonth").addEventListener("click", () => {
  if (--view.month < 0) {
    view.month = 11;
    view.year--;
  }
  renderCalendar();
});
document.getElementById("nextMonth").addEventListener("click", () => {
  if (++view.month > 11) {
    view.month = 0;
    view.year++;
  }
  renderCalendar();
});
document.getElementById("todayBtn").addEventListener("click", () => {
  const now = new Date();
  view.year = now.getFullYear();
  view.month = now.getMonth();
  selectDate(todayKey());
});

document.getElementById("todoForm").addEventListener("submit", (e) => {
  e.preventDefault();
  addTodo(todoInput.value);
  todoInput.value = "";
  todoInput.focus();
});

/* ---------- 초기화 ---------- */
(function init() {
  const now = new Date();
  view.year = now.getFullYear();
  view.month = now.getMonth();
  selectedKey = todayKey(); // 오늘 날짜를 기본 선택
  renderCalendar();
  renderTodos();
})();

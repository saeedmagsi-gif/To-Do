/* Focus To-Do Local Web App — Frontend Controller */

(() => {
  "use strict";

  const SMART_VIEWS = [
    {
      key: "inbox",
      label: "Inbox",
      color: "#3B82F6",
      icon: `<svg viewBox="0 0 20 20" width="16" height="16"><path d="M3 10.5L5.2 4.5h9.6L17 10.5V16a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1v-5.5z" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round"/><path d="M3 10.5h4.2l1.1 2h3.4l1.1-2H17" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round"/></svg>`,
    },
    {
      key: "today",
      label: "Today",
      color: "#F59E0B",
      icon: `<svg viewBox="0 0 20 20" width="16" height="16"><circle cx="10" cy="10" r="3.6" fill="none" stroke="currentColor" stroke-width="1.7"/><path d="M10 2.5v2M10 15.5v2M2.5 10h2M15.5 10h2M4.7 4.7l1.4 1.4M13.9 13.9l1.4 1.4M15.3 4.7l-1.4 1.4M6.1 13.9l-1.4 1.4" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"/></svg>`,
    },
    {
      key: "upcoming",
      label: "Upcoming",
      color: "#8B5CF6",
      icon: `<svg viewBox="0 0 20 20" width="16" height="16"><rect x="3" y="4.5" width="14" height="12.5" rx="2" fill="none" stroke="currentColor" stroke-width="1.7"/><path d="M3 8.5h14M7 2.8v3M13 2.8v3" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"/></svg>`,
    },
    {
      key: "all",
      label: "All Tasks",
      color: "#64748B",
      icon: `<svg viewBox="0 0 20 20" width="16" height="16"><path d="M4 5.5h12M4 10h12M4 14.5h12" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg>`,
    },
    {
      key: "completed",
      label: "Completed",
      color: "#10B981",
      icon: `<svg viewBox="0 0 20 20" width="16" height="16"><circle cx="10" cy="10" r="7" fill="none" stroke="currentColor" stroke-width="1.7"/><path d="M6.8 10.2l2.1 2.2 4.4-4.7" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>`,
    },
  ];

  const MONTH_NAMES = [
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
  ];

  const state = {
    theme: "light",
    today: "",
    colors: ["#3B82F6", "#10B981", "#8B5CF6", "#F59E0B", "#EF4444", "#EC4899", "#06B6D4", "#6366F1"],
    lists: [],
    counts: {},
    tasks: [],
    activeView: "today",
    activeListId: null,
    selectedTaskId: null,
    search: "",
    priorityFilter: "all",
    sortBy: "smart",
    showCompleted: false,

    // Quick-add state
    quickPriority: 2,
    quickDueDate: null,
    quickListId: null,

    // Detail inspector state
    detailPriority: 2,

    // Project modal state
    editingProjectId: null,
    projectModalColor: "#3B82F6",

    // Calendar datepicker state
    calYear: new Date().getFullYear(),
    calMonth: new Date().getMonth(),
    calSelected: null,
    calOnSelect: null,

    // Context menu state
    contextProject: null,
    confirmCallback: null,
  };

  // DOM references
  const els = {
    sidebar: document.getElementById("sidebar"),
    mobileBackdrop: document.getElementById("mobile-backdrop"),
    sidebarOpenBtn: document.getElementById("sidebar-open-btn"),
    sidebarCloseBtn: document.getElementById("sidebar-close-btn"),
    smartViewsList: document.getElementById("smart-views-list"),
    projectsList: document.getElementById("projects-list"),
    newProjectBtn: document.getElementById("new-project-btn"),
    themeToggleBtn: document.getElementById("theme-toggle-btn"),
    themeIcon: document.getElementById("theme-icon"),
    themeLabel: document.getElementById("theme-label"),
    shortcutsBtn: document.getElementById("shortcuts-btn"),

    viewProjectDot: document.getElementById("view-project-dot"),
    viewTitle: document.getElementById("view-title"),
    viewSubtitle: document.getElementById("view-subtitle"),
    editActiveProjectBtn: document.getElementById("edit-active-project-btn"),
    clearCompletedBtn: document.getElementById("clear-completed-btn"),

    searchInput: document.getElementById("search-input"),
    clearSearchBtn: document.getElementById("clear-search-btn"),
    priorityFilter: document.getElementById("priority-filter"),
    sortSelect: document.getElementById("sort-select"),
    showDoneWrap: document.getElementById("show-done-wrap"),
    showDoneCheckbox: document.getElementById("show-done-checkbox"),

    quickAddForm: document.getElementById("quick-add-form"),
    quickTitleInput: document.getElementById("quick-title-input"),
    quickPrioritySelect: document.getElementById("quick-priority-select"),
    quickDueBtn: document.getElementById("quick-due-btn"),
    quickDueLabel: document.getElementById("quick-due-label"),
    quickListSelect: document.getElementById("quick-list-select"),

    taskList: document.getElementById("task-list"),

    detailPanel: document.getElementById("detail-panel"),
    detailCloseBtn: document.getElementById("detail-close-btn"),
    detailForm: document.getElementById("detail-form"),
    detailCompleted: document.getElementById("detail-completed"),
    detailCompletedText: document.getElementById("detail-completed-text"),
    detailTitle: document.getElementById("detail-title"),
    detailPriorityGroup: document.getElementById("detail-priority-group"),
    detailDueInput: document.getElementById("detail-due-input"),
    detailCalendarBtn: document.getElementById("detail-calendar-btn"),
    detailDueError: document.getElementById("detail-due-error"),
    detailListSelect: document.getElementById("detail-list-select"),
    detailNotes: document.getElementById("detail-notes"),
    detailTimestamps: document.getElementById("detail-timestamps"),
    detailDeleteBtn: document.getElementById("detail-delete-btn"),

    projectModal: document.getElementById("project-modal"),
    projectModalTitle: document.getElementById("project-modal-title"),
    projectForm: document.getElementById("project-form"),
    projectNameInput: document.getElementById("project-name-input"),
    projectColorSwatches: document.getElementById("project-color-swatches"),
    projectFormError: document.getElementById("project-form-error"),
    projectSubmitBtn: document.getElementById("project-submit-btn"),

    datepickerModal: document.getElementById("datepicker-modal"),
    calPrevBtn: document.getElementById("cal-prev-btn"),
    calNextBtn: document.getElementById("cal-next-btn"),
    calMonthLabel: document.getElementById("cal-month-label"),
    calendarGrid: document.getElementById("calendar-grid"),

    confirmModal: document.getElementById("confirm-modal"),
    confirmModalTitle: document.getElementById("confirm-modal-title"),
    confirmModalMessage: document.getElementById("confirm-modal-message"),
    confirmOkBtn: document.getElementById("confirm-ok-btn"),

    shortcutsModal: document.getElementById("shortcuts-modal"),

    contextMenu: document.getElementById("project-context-menu"),
    ctxEditProject: document.getElementById("ctx-edit-project"),
    ctxDeleteProject: document.getElementById("ctx-delete-project"),

    toastContainer: document.getElementById("toast-container"),
  };

  // ------------------------------------------------------------------
  // API Helper
  // ------------------------------------------------------------------

  async function api(url, options = {}) {
    const config = {
      headers: { "Content-Type": "application/json" },
      ...options,
    };
    if (config.body && typeof config.body !== "string") {
      config.body = JSON.stringify(config.body);
    }
    const response = await fetch(url, config);
    const data = await response.json().catch(() => ({}));
    if (!response.ok) {
      throw new Error(data.error || `Request failed (${response.status})`);
    }
    return data;
  }

  // ------------------------------------------------------------------
  // Date Utilities (matching backend semantics)
  // ------------------------------------------------------------------

  function getTodayIso() {
    if (state.today) return state.today;
    const now = new Date();
    return toIsoDate(now.getFullYear(), now.getMonth() + 1, now.getDate());
  }

  function toIsoDate(year, month, day) {
    return `${String(year).padStart(4, "0")}-${String(month).padStart(2, "0")}-${String(day).padStart(2, "0")}`;
  }

  function parseIsoDate(iso) {
    if (!iso || !/^\d{4}-\d{2}-\d{2}$/.test(iso)) return null;
    const [y, m, d] = iso.split("-").map(Number);
    const dt = new Date(y, m - 1, d);
    if (dt.getFullYear() !== y || dt.getMonth() !== m - 1 || dt.getDate() !== d) return null;
    return dt;
  }

  function offsetIso(days) {
    const base = parseIsoDate(getTodayIso()) || new Date();
    base.setDate(base.getDate() + days);
    return toIsoDate(base.getFullYear(), base.getMonth() + 1, base.getDate());
  }

  function formatDueClient(iso) {
    const parsed = parseIsoDate(iso);
    if (!parsed) return { label: "No Date", status: "none" };
    const ref = parseIsoDate(getTodayIso()) || new Date();
    const diffMs = Date.UTC(parsed.getFullYear(), parsed.getMonth(), parsed.getDate()) -
      Date.UTC(ref.getFullYear(), ref.getMonth(), ref.getDate());
    const delta = Math.round(diffMs / 86400000);
    const shortMonth = parsed.toLocaleString("en-US", { month: "short" });
    const dayStr = String(parsed.getDate()).padStart(2, "0");

    if (delta < -1) return { label: `Overdue (${shortMonth} ${dayStr})`, status: "overdue" };
    if (delta === -1) return { label: "Yesterday", status: "overdue" };
    if (delta === 0) return { label: "Today", status: "today" };
    if (delta === 1) return { label: "Tomorrow", status: "soon" };
    if (delta >= 2 && delta <= 6) {
      const weekday = parsed.toLocaleString("en-US", { weekday: "short" });
      return { label: `${weekday}, ${shortMonth} ${dayStr}`, status: "soon" };
    }
    if (parsed.getFullYear() === ref.getFullYear()) {
      return { label: `${shortMonth} ${dayStr}`, status: "normal" };
    }
    return { label: `${shortMonth} ${dayStr}, ${parsed.getFullYear()}`, status: "normal" };
  }

  function escapeHtml(text) {
    return String(text ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  // ------------------------------------------------------------------
  // Toast Notifications
  // ------------------------------------------------------------------

  function showToast(message, isError = false) {
    const el = document.createElement("div");
    el.className = `toast${isError ? " error" : ""}`;
    el.textContent = message;
    els.toastContainer.appendChild(el);
    requestAnimationFrame(() => el.classList.add("show"));
    setTimeout(() => {
      el.classList.remove("show");
      setTimeout(() => el.remove(), 220);
    }, 2600);
  }

  // ------------------------------------------------------------------
  // Theme Management
  // ------------------------------------------------------------------

  function applyTheme(theme) {
    state.theme = theme === "dark" ? "dark" : "light";
    document.documentElement.setAttribute("data-theme", state.theme);
    if (state.theme === "light") {
      els.themeIcon.innerHTML = `<svg viewBox="0 0 20 20" width="15" height="15"><path d="M15.8 12.6A6.5 6.5 0 0 1 7.4 4.2a6.5 6.5 0 1 0 8.4 8.4z" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round"/></svg>`;
      els.themeLabel.textContent = "Dark Mode";
    } else {
      els.themeIcon.innerHTML = `<svg viewBox="0 0 20 20" width="15" height="15"><circle cx="10" cy="10" r="3.6" fill="none" stroke="currentColor" stroke-width="1.7"/><path d="M10 2.5v2M10 15.5v2M2.5 10h2M15.5 10h2M4.7 4.7l1.4 1.4M13.9 13.9l1.4 1.4M15.3 4.7l-1.4 1.4M6.1 13.9l-1.4 1.4" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"/></svg>`;
      els.themeLabel.textContent = "Light Mode";
    }
  }

  async function toggleTheme() {
    const next = state.theme === "light" ? "dark" : "light";
    applyTheme(next);
    try {
      await api("/api/settings", { method: "PATCH", body: { theme: next } });
    } catch (err) {
      showToast(err.message, true);
    }
  }

  // ------------------------------------------------------------------
  // Data Loading
  // ------------------------------------------------------------------

  async function bootstrap() {
    try {
      const data = await api("/api/bootstrap");
      state.lists = data.lists || [];
      state.counts = data.counts || {};
      state.today = data.today || getTodayIso();
      if (Array.isArray(data.colors) && data.colors.length) {
        state.colors = data.colors;
      }
      applyTheme(data.settings?.theme || "light");
      syncQuickDefaultsForView();
      renderSidebar();
      renderProjectSelects();
      await loadTasks();
    } catch (err) {
      showToast(`Failed to connect to local server: ${err.message}`, true);
    }
  }

  async function loadTasks() {
    const params = new URLSearchParams();
    params.set("view", state.activeView);
    if (state.activeView === "list" && state.activeListId !== null) {
      params.set("list_id", String(state.activeListId));
    }
    if (state.search.trim()) {
      params.set("search", state.search.trim());
    }
    if (state.priorityFilter !== "all") {
      params.set("priority", state.priorityFilter);
    }
    params.set("sort_by", state.sortBy);
    params.set("show_completed", state.showCompleted ? "true" : "false");

    try {
      const data = await api(`/api/tasks?${params.toString()}`);
      state.tasks = data.tasks || [];
      state.counts = data.counts || state.counts;
      if (data.today) state.today = data.today;

      renderSidebar();
      renderViewHeader();
      renderTaskList();
      refreshSelectedDetail();
    } catch (err) {
      showToast(err.message, true);
    }
  }

  // ------------------------------------------------------------------
  // Rendering: Sidebar & Header
  // ------------------------------------------------------------------

  function renderSidebar() {
    // Smart Views
    els.smartViewsList.innerHTML = SMART_VIEWS.map((view) => {
      const isActive = state.activeView === view.key && state.activeListId === null;
      const count = state.counts[view.key] || 0;
      const overdue = view.key === "today" ? (state.counts.overdue || 0) : 0;
      const badgeHtml = count > 0
        ? `<span class="nav-badge${overdue > 0 ? " alert" : ""}">${count}</span>`
        : "";
      return `
        <button type="button" class="nav-item${isActive ? " active" : ""}" data-view="${view.key}">
          <span class="nav-icon" style="color:${isActive ? "currentColor" : view.color}">${view.icon}</span>
          <span class="nav-label">${escapeHtml(view.label)}</span>
          ${badgeHtml}
        </button>
      `;
    }).join("");

    // Custom Projects
    if (!state.lists.length) {
      els.projectsList.innerHTML = `<div class="empty-projects-hint">No projects yet.<br>Click "+ New" to add one.</div>`;
    } else {
      els.projectsList.innerHTML = state.lists.map((proj) => {
        const isActive = state.activeView === "list" && state.activeListId === proj.id;
        const count = state.counts[`list:${proj.id}`] || 0;
        const badgeHtml = count > 0
          ? `<span class="nav-badge project-count-hide-on-hover">${count}</span>`
          : "";
        return `
          <div class="nav-item${isActive ? " active" : ""}" data-list-id="${proj.id}" role="button" tabindex="0">
            <span class="project-dot" style="background:${escapeHtml(proj.color)}"></span>
            <span class="nav-label">${escapeHtml(proj.name)}</span>
            ${badgeHtml}
            <span class="project-row-actions">
              <button type="button" class="mini-icon-btn" data-edit-list="${proj.id}" title="Edit project" aria-label="Edit ${escapeHtml(proj.name)}">
                <svg viewBox="0 0 20 20" width="13" height="13"><path d="M13.8 3.6l2.6 2.6-9.2 9.2H4.6v-2.6l9.2-9.2z" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round"/></svg>
              </button>
              <button type="button" class="mini-icon-btn danger" data-delete-list="${proj.id}" title="Delete project" aria-label="Delete ${escapeHtml(proj.name)}">
                <svg viewBox="0 0 20 20" width="13" height="13"><path d="M4.5 6h11M8 6V4.5h4V6M6 6l.7 10h6.6L14 6" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg>
              </button>
            </span>
          </div>
        `;
      }).join("");
    }
  }

  function getActiveProject() {
    if (state.activeView !== "list" || state.activeListId === null) return null;
    return state.lists.find((item) => item.id === state.activeListId) || null;
  }

  function renderViewHeader() {
    const project = getActiveProject();
    if (project) {
      els.viewProjectDot.style.background = project.color;
      els.viewProjectDot.classList.remove("hidden");
      els.viewTitle.textContent = project.name;
      els.editActiveProjectBtn.classList.remove("hidden");
    } else {
      els.viewProjectDot.classList.add("hidden");
      els.editActiveProjectBtn.classList.add("hidden");
      const meta = SMART_VIEWS.find((v) => v.key === state.activeView);
      els.viewTitle.textContent = meta ? meta.label : "Tasks";
    }

    // Subtitle
    const count = state.tasks.length;
    const taskWord = count === 1 ? "task" : "tasks";
    if (state.activeView === "today") {
      const todayObj = parseIsoDate(getTodayIso()) || new Date();
      const dateStr = todayObj.toLocaleDateString("en-US", { weekday: "long", month: "short", day: "numeric" });
      const overdue = state.counts.overdue || 0;
      els.viewSubtitle.textContent = overdue > 0
        ? `${dateStr} · ${overdue} overdue`
        : `${dateStr} · ${count} ${taskWord}`;
    } else {
      els.viewSubtitle.textContent = `${count} ${taskWord}`;
    }

    // Show Clear Completed button in Completed view or whenever completed tasks exist & visible
    const completedTotal = state.counts.completed || 0;
    const showClear = state.activeView === "completed" && completedTotal > 0;
    els.clearCompletedBtn.classList.toggle("hidden", !showClear);

    // Hide "Show Done" checkbox in Completed view (always completed)
    els.showDoneWrap.classList.toggle("hidden", state.activeView === "completed");
  }

  function renderProjectSelects() {
    const optionsHtml = [
      `<option value="">📥 Inbox</option>`,
      ...state.lists.map((p) => `<option value="${p.id}">● ${escapeHtml(p.name)}</option>`),
    ].join("");

    els.quickListSelect.innerHTML = optionsHtml;
    els.quickListSelect.value = state.quickListId !== null ? String(state.quickListId) : "";

    const detailVal = els.detailListSelect.value;
    els.detailListSelect.innerHTML = optionsHtml;
    if (detailVal && state.lists.some((p) => String(p.id) === detailVal)) {
      els.detailListSelect.value = detailVal;
    } else {
      els.detailListSelect.value = "";
    }
  }

  function syncQuickDefaultsForView() {
    if (state.activeView === "today") {
      state.quickDueDate = getTodayIso();
      state.quickListId = null;
    } else if (state.activeView === "upcoming") {
      state.quickDueDate = offsetIso(1);
      state.quickListId = null;
    } else if (state.activeView === "list" && state.activeListId !== null) {
      state.quickDueDate = null;
      state.quickListId = state.activeListId;
    } else {
      state.quickDueDate = null;
      state.quickListId = null;
    }
    renderQuickMeta();
  }

  function renderQuickMeta() {
    els.quickPrioritySelect.value = String(state.quickPriority);
    els.quickPrioritySelect.className = `meta-pill-select prio-${state.quickPriority}`;

    const due = formatDueClient(state.quickDueDate);
    els.quickDueLabel.textContent = `📅 ${due.label}`;
    els.quickDueBtn.className = `meta-pill-btn due-${due.status}`;

    els.quickListSelect.value = state.quickListId !== null ? String(state.quickListId) : "";
  }

  // ------------------------------------------------------------------
  // Rendering: Task List
  // ------------------------------------------------------------------

  function renderTaskList() {
    if (!state.tasks.length) {
      const empty = getEmptyStateCopy();
      els.taskList.innerHTML = `
        <div class="empty-state">
          <div class="empty-state-icon" aria-hidden="true">
            <svg viewBox="0 0 24 24" width="26" height="26"><path d="M9 12.5l2.2 2.2L15.8 9.8" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/><circle cx="12" cy="12" r="9" fill="none" stroke="currentColor" stroke-width="1.8"/></svg>
          </div>
          <h3>${escapeHtml(empty.title)}</h3>
          <p>${escapeHtml(empty.body)}</p>
        </div>
      `;
      return;
    }

    els.taskList.innerHTML = state.tasks.map((task) => {
      const isSelected = task.id === state.selectedTaskId;
      const checkSvg = task.completed
        ? `<svg viewBox="0 0 16 16" width="12" height="12"><path d="M3.5 8.3L6.6 11.4L12.7 4.8" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/></svg>`
        : "";

      const pills = [];
      if (task.due_label) {
        const dueStatus = task.completed ? "normal" : task.due_status;
        pills.push(`<span class="pill pill-due-${dueStatus}">📅 ${escapeHtml(task.due_label)}</span>`);
      }
      pills.push(`<span class="pill pill-prio-${task.priority}">⚑ ${escapeHtml(task.priority_label)}</span>`);
      if (state.activeView !== "list") {
        const projLabel = task.list_name || "Inbox";
        const dotColor = task.list_color || "#64748B";
        pills.push(
          `<span class="pill pill-project"><span class="project-dot" style="background:${escapeHtml(dotColor)};width:7px;height:7px;"></span>${escapeHtml(projLabel)}</span>`
        );
      }

      const notesHtml = task.notes
        ? `<div class="task-notes-preview">${escapeHtml(task.notes.split("\n")[0])}</div>`
        : "";

      return `
        <article class="task-card${task.completed ? " completed" : ""}${isSelected ? " selected" : ""}" data-task-id="${task.id}" role="listitem">
          <button type="button" class="task-check-btn prio-${task.priority}${task.completed ? " checked" : ""}" data-toggle-task="${task.id}" title="${task.completed ? "Mark incomplete" : "Mark complete"}" aria-label="${task.completed ? "Mark incomplete" : "Mark complete"}">
            ${checkSvg}
          </button>
          <div class="task-content">
            <div class="task-title">${escapeHtml(task.title)}</div>
            ${notesHtml}
            <div class="task-meta-row">${pills.join("")}</div>
          </div>
          <button type="button" class="task-delete-btn" data-delete-task="${task.id}" title="Delete task" aria-label="Delete task">
            <svg viewBox="0 0 20 20" width="15" height="15"><path d="M5 6h10M8.2 6V4.5h3.6V6M6.5 6l.6 9.8h5.8L13.5 6" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg>
          </button>
        </article>
      `;
    }).join("");
  }

  function getEmptyStateCopy() {
    if (state.search.trim() || state.priorityFilter !== "all") {
      return {
        title: "No matching tasks",
        body: "Try clearing your search query or changing the priority filter.",
      };
    }
    switch (state.activeView) {
      case "today":
        return { title: "You're all caught up for today", body: "Add a task above to plan your day." };
      case "inbox":
        return { title: "Inbox is clear", body: "Capture quick tasks here and organize them into projects later." };
      case "upcoming":
        return { title: "No upcoming tasks", body: "Schedule tasks with a future due date to see them here." };
      case "completed":
        return { title: "No completed tasks yet", body: "Check off tasks as you finish them to track progress." };
      case "list":
        return { title: "This project is empty", body: "Add your first task to this project using the bar above." };
      default:
        return { title: "No tasks yet", body: "Start by adding your first task above." };
    }
  }

  // ------------------------------------------------------------------
  // Task Detail Inspector
  // ------------------------------------------------------------------

  function openTaskDetail(taskId) {
    const task = state.tasks.find((t) => t.id === taskId);
    if (!task) return;
    state.selectedTaskId = task.id;
    populateDetailForm(task);
    els.detailPanel.classList.remove("hidden");
    updateMobileBackdrop();
    renderTaskList();
  }

  function populateDetailForm(task) {
    els.detailCompleted.checked = !!task.completed;
    els.detailCompletedText.textContent = task.completed ? "Completed" : "Mark as completed";
    els.detailTitle.value = task.title;
    setDetailPriority(task.priority);
    els.detailDueInput.value = task.due_date || "";
    els.detailDueError.classList.add("hidden");
    renderProjectSelects();
    els.detailListSelect.value = task.list_id !== null ? String(task.list_id) : "";
    els.detailNotes.value = task.notes || "";

    const lines = [];
    if (task.created_at) lines.push(`Created: ${task.created_at.replace("T", " ")}`);
    if (task.updated_at) lines.push(`Updated: ${task.updated_at.replace("T", " ")}`);
    if (task.completed && task.completed_at) lines.push(`Completed: ${task.completed_at.replace("T", " ")}`);
    els.detailTimestamps.innerHTML = lines.map((l) => `<span>${escapeHtml(l)}</span>`).join("");
  }

  function setDetailPriority(prio) {
    state.detailPriority = Number(prio);
    els.detailPriorityGroup.querySelectorAll(".prio-seg-btn").forEach((btn) => {
      btn.classList.toggle("active", Number(btn.dataset.priority) === state.detailPriority);
    });
  }

  function refreshSelectedDetail() {
    if (state.selectedTaskId === null) return;
    const found = state.tasks.find((t) => t.id === state.selectedTaskId);
    if (found) {
      populateDetailForm(found);
    } else {
      closeTaskDetail();
    }
  }

  function closeTaskDetail() {
    state.selectedTaskId = null;
    els.detailPanel.classList.add("hidden");
    updateMobileBackdrop();
    renderTaskList();
  }

  // ------------------------------------------------------------------
  // Task CRUD Actions
  // ------------------------------------------------------------------

  async function handleQuickAdd(e) {
    e.preventDefault();
    const title = els.quickTitleInput.value.trim();
    if (!title) {
      els.quickTitleInput.focus();
      return;
    }

    try {
      await api("/api/tasks", {
        method: "POST",
        body: {
          title,
          priority: state.quickPriority,
          due_date: state.quickDueDate,
          list_id: state.quickListId,
        },
      });
      els.quickTitleInput.value = "";
      if (state.activeView === "completed") {
        showToast("Task added to Inbox");
      } else {
        showToast("Task added");
      }
      await loadTasks();
      els.quickTitleInput.focus();
    } catch (err) {
      showToast(err.message, true);
    }
  }

  async function handleToggleTask(taskId) {
    try {
      const res = await api(`/api/tasks/${taskId}/toggle`, { method: "POST" });
      showToast(res.task.completed ? "Task completed" : "Task reopened");
      await loadTasks();
    } catch (err) {
      showToast(err.message, true);
    }
  }

  async function handleSaveDetail(e) {
    e.preventDefault();
    if (state.selectedTaskId === null) return;

    const title = els.detailTitle.value.trim();
    if (!title) {
      showToast("Task title cannot be empty.", true);
      els.detailTitle.focus();
      return;
    }

    els.detailDueError.classList.add("hidden");
    const listVal = els.detailListSelect.value;

    try {
      await api(`/api/tasks/${state.selectedTaskId}`, {
        method: "PATCH",
        body: {
          title,
          notes: els.detailNotes.value,
          priority: state.detailPriority,
          due_date: els.detailDueInput.value.trim() || null,
          list_id: listVal === "" ? null : Number(listVal),
          completed: els.detailCompleted.checked,
        },
      });
      showToast("Task saved");
      await loadTasks();
    } catch (err) {
      if (err.message.toLowerCase().includes("yyyy-mm-dd")) {
        els.detailDueError.textContent = err.message;
        els.detailDueError.classList.remove("hidden");
      } else {
        showToast(err.message, true);
      }
    }
  }

  async function handleDeleteTask(taskId) {
    try {
      await api(`/api/tasks/${taskId}`, { method: "DELETE" });
      if (state.selectedTaskId === taskId) {
        closeTaskDetail();
      }
      showToast("Task deleted");
      await loadTasks();
    } catch (err) {
      showToast(err.message, true);
    }
  }

  function promptClearCompleted() {
    const count = state.counts.completed || 0;
    if (!count) return;
    openConfirmModal(
      "Clear Completed Tasks",
      `Permanently delete all ${count} completed ${count === 1 ? "task" : "tasks"}? This cannot be undone.`,
      "Clear Completed",
      async () => {
        try {
          const res = await api("/api/tasks/completed", { method: "DELETE" });
          if (state.selectedTaskId !== null) closeTaskDetail();
          showToast(`Cleared ${res.cleared} completed ${res.cleared === 1 ? "task" : "tasks"}`);
          await loadTasks();
        } catch (err) {
          showToast(err.message, true);
        }
      }
    );
  }

  // ------------------------------------------------------------------
  // Project CRUD & Modal
  // ------------------------------------------------------------------

  function openProjectModal(project = null) {
    state.editingProjectId = project ? project.id : null;
    state.projectModalColor = project ? project.color : state.colors[0];
    els.projectModalTitle.textContent = project ? "Edit Project" : "Create New Project";
    els.projectSubmitBtn.textContent = project ? "Save Project" : "Create Project";
    els.projectNameInput.value = project ? project.name : "";
    els.projectFormError.classList.add("hidden");
    renderColorSwatches();
    openModal("project-modal");
    setTimeout(() => {
      els.projectNameInput.focus();
      els.projectNameInput.select();
    }, 10);
  }

  function renderColorSwatches() {
    els.projectColorSwatches.innerHTML = state.colors.map((color) => `
      <button type="button" class="swatch-btn${color.toUpperCase() === state.projectModalColor.toUpperCase() ? " selected" : ""}" data-swatch-color="${color}" aria-label="Color ${color}">
        <span class="swatch-inner" style="background:${color}"></span>
      </button>
    `).join("");
  }

  async function handleProjectSubmit(e) {
    e.preventDefault();
    const name = els.projectNameInput.value.trim();
    if (!name) {
      els.projectFormError.textContent = "Please enter a project name.";
      els.projectFormError.classList.remove("hidden");
      return;
    }

    try {
      let res;
      if (state.editingProjectId !== null) {
        res = await api(`/api/lists/${state.editingProjectId}`, {
          method: "PATCH",
          body: { name, color: state.projectModalColor },
        });
        showToast("Project updated");
      } else {
        res = await api("/api/lists", {
          method: "POST",
          body: { name, color: state.projectModalColor },
        });
        showToast("Project created");
      }
      state.lists = res.lists || state.lists;
      state.counts = res.counts || state.counts;
      closeModal("project-modal");
      renderProjectSelects();
      if (state.editingProjectId === null && res.list) {
        selectView("list", res.list.id);
      } else {
        await loadTasks();
      }
    } catch (err) {
      els.projectFormError.textContent = err.message;
      els.projectFormError.classList.remove("hidden");
    }
  }

  function promptDeleteProject(project) {
    openConfirmModal(
      "Delete Project",
      `Delete project "${project.name}"? Any tasks in this project will safely move to Inbox.`,
      "Delete Project",
      async () => {
        try {
          const res = await api(`/api/lists/${project.id}`, { method: "DELETE" });
          state.lists = res.lists || [];
          state.counts = res.counts || state.counts;
          if (state.activeView === "list" && state.activeListId === project.id) {
            state.activeView = "inbox";
            state.activeListId = null;
            syncQuickDefaultsForView();
          }
          if (state.quickListId === project.id) {
            state.quickListId = null;
          }
          renderProjectSelects();
          renderQuickMeta();
          showToast(`Deleted "${project.name}" — tasks moved to Inbox`);
          await loadTasks();
        } catch (err) {
          showToast(err.message, true);
        }
      }
    );
  }

  // ------------------------------------------------------------------
  // Calendar Date Picker Modal
  // ------------------------------------------------------------------

  function openDatePicker(initialIso, onSelect) {
    const parsed = parseIsoDate(initialIso);
    const ref = parsed || parseIsoDate(getTodayIso()) || new Date();
    state.calSelected = parsed ? initialIso : null;
    state.calYear = ref.getFullYear();
    state.calMonth = ref.getMonth();
    state.calOnSelect = onSelect;
    renderCalendar();
    openModal("datepicker-modal");
  }

  function renderCalendar() {
    els.calMonthLabel.textContent = `${MONTH_NAMES[state.calMonth]} ${state.calYear}`;
    const firstDay = new Date(state.calYear, state.calMonth, 1);
    const daysInMonth = new Date(state.calYear, state.calMonth + 1, 0).getDate();
    const startOffset = (firstDay.getDay() + 6) % 7; // Monday = 0
    const todayStr = getTodayIso();

    const cells = [];
    for (let i = 0; i < startOffset; i += 1) {
      cells.push(`<span></span>`);
    }
    for (let day = 1; day <= daysInMonth; day += 1) {
      const iso = toIsoDate(state.calYear, state.calMonth + 1, day);
      const classes = ["cal-day-btn"];
      if (iso === todayStr) classes.push("today");
      if (iso === state.calSelected) classes.push("selected");
      cells.push(`<button type="button" class="${classes.join(" ")}" data-cal-date="${iso}">${day}</button>`);
    }
    els.calendarGrid.innerHTML = cells.join("");
  }

  function chooseCalendarDate(isoOrNull) {
    if (typeof state.calOnSelect === "function") {
      state.calOnSelect(isoOrNull);
    }
    closeModal("datepicker-modal");
  }

  // ------------------------------------------------------------------
  // Modals, Context Menu, Navigation
  // ------------------------------------------------------------------

  function openModal(id) {
    document.getElementById(id)?.classList.remove("hidden");
  }

  function closeModal(id) {
    document.getElementById(id)?.classList.add("hidden");
  }

  function closeAllModals() {
    ["project-modal", "datepicker-modal", "confirm-modal", "shortcuts-modal"].forEach(closeModal);
    hideContextMenu();
  }

  function hasOpenModal() {
    return ["project-modal", "datepicker-modal", "confirm-modal", "shortcuts-modal"].some(
      (id) => !document.getElementById(id).classList.contains("hidden")
    );
  }

  function openConfirmModal(title, message, okLabel, onConfirm) {
    els.confirmModalTitle.textContent = title;
    els.confirmModalMessage.textContent = message;
    els.confirmOkBtn.textContent = okLabel;
    state.confirmCallback = onConfirm;
    openModal("confirm-modal");
  }

  function showContextMenu(x, y, project) {
    state.contextProject = project;
    els.contextMenu.style.left = `${Math.min(x, window.innerWidth - 170)}px`;
    els.contextMenu.style.top = `${Math.min(y, window.innerHeight - 90)}px`;
    els.contextMenu.classList.remove("hidden");
  }

  function hideContextMenu() {
    els.contextMenu.classList.add("hidden");
    state.contextProject = null;
  }

  function selectView(view, listId = null) {
    state.activeView = view;
    state.activeListId = listId;
    syncQuickDefaultsForView();
    closeMobileSidebar();
    loadTasks();
  }

  function openMobileSidebar() {
    els.sidebar.classList.add("open");
    updateMobileBackdrop();
  }

  function closeMobileSidebar() {
    els.sidebar.classList.remove("open");
    updateMobileBackdrop();
  }

  function updateMobileBackdrop() {
    const sidebarOpen = els.sidebar.classList.contains("open");
    const detailOverlay = window.innerWidth <= 1024 && !els.detailPanel.classList.contains("hidden");
    els.mobileBackdrop.classList.toggle("hidden", !(sidebarOpen || detailOverlay));
  }

  // ------------------------------------------------------------------
  // Event Listeners
  // ------------------------------------------------------------------

  function bindEvents() {
    // Sidebar navigation
    els.smartViewsList.addEventListener("click", (e) => {
      const btn = e.target.closest("[data-view]");
      if (btn) selectView(btn.dataset.view, null);
    });

    els.projectsList.addEventListener("click", (e) => {
      const editBtn = e.target.closest("[data-edit-list]");
      if (editBtn) {
        e.stopPropagation();
        const proj = state.lists.find((p) => p.id === Number(editBtn.dataset.editList));
        if (proj) openProjectModal(proj);
        return;
      }
      const delBtn = e.target.closest("[data-delete-list]");
      if (delBtn) {
        e.stopPropagation();
        const proj = state.lists.find((p) => p.id === Number(delBtn.dataset.deleteList));
        if (proj) promptDeleteProject(proj);
        return;
      }
      const row = e.target.closest("[data-list-id]");
      if (row) selectView("list", Number(row.dataset.listId));
    });

    els.projectsList.addEventListener("keydown", (e) => {
      if (e.key === "Enter" || e.key === " ") {
        const row = e.target.closest("[data-list-id]");
        if (row && e.target === row) {
          e.preventDefault();
          selectView("list", Number(row.dataset.listId));
        }
      }
    });

    els.projectsList.addEventListener("contextmenu", (e) => {
      const row = e.target.closest("[data-list-id]");
      if (!row) return;
      e.preventDefault();
      const proj = state.lists.find((p) => p.id === Number(row.dataset.listId));
      if (proj) showContextMenu(e.clientX, e.clientY, proj);
    });

    els.ctxEditProject.addEventListener("click", () => {
      const proj = state.contextProject;
      hideContextMenu();
      if (proj) openProjectModal(proj);
    });

    els.ctxDeleteProject.addEventListener("click", () => {
      const proj = state.contextProject;
      hideContextMenu();
      if (proj) promptDeleteProject(proj);
    });

    document.addEventListener("click", (e) => {
      if (!els.contextMenu.classList.contains("hidden") && !els.contextMenu.contains(e.target)) {
        hideContextMenu();
      }
    });

    // Sidebar & header buttons
    els.newProjectBtn.addEventListener("click", () => openProjectModal(null));
    els.editActiveProjectBtn.addEventListener("click", () => {
      const proj = getActiveProject();
      if (proj) openProjectModal(proj);
    });
    els.clearCompletedBtn.addEventListener("click", promptClearCompleted);
    els.themeToggleBtn.addEventListener("click", toggleTheme);
    els.shortcutsBtn.addEventListener("click", () => openModal("shortcuts-modal"));
    els.sidebarOpenBtn.addEventListener("click", openMobileSidebar);
    els.sidebarCloseBtn.addEventListener("click", closeMobileSidebar);
    els.mobileBackdrop.addEventListener("click", () => {
      closeMobileSidebar();
      if (window.innerWidth <= 1024) closeTaskDetail();
    });

    // Search, filter, sort
    let searchTimer = null;
    els.searchInput.addEventListener("input", () => {
      state.search = els.searchInput.value;
      els.clearSearchBtn.classList.toggle("hidden", !state.search);
      clearTimeout(searchTimer);
      searchTimer = setTimeout(loadTasks, 140);
    });

    els.clearSearchBtn.addEventListener("click", () => {
      els.searchInput.value = "";
      state.search = "";
      els.clearSearchBtn.classList.add("hidden");
      loadTasks();
      els.searchInput.focus();
    });

    els.priorityFilter.addEventListener("change", () => {
      state.priorityFilter = els.priorityFilter.value;
      loadTasks();
    });

    els.sortSelect.addEventListener("change", () => {
      state.sortBy = els.sortSelect.value;
      loadTasks();
    });

    els.showDoneCheckbox.addEventListener("change", () => {
      state.showCompleted = els.showDoneCheckbox.checked;
      loadTasks();
    });

    // Quick-add controls
    els.quickAddForm.addEventListener("submit", handleQuickAdd);
    els.quickPrioritySelect.addEventListener("change", () => {
      state.quickPriority = Number(els.quickPrioritySelect.value);
      renderQuickMeta();
    });
    els.quickListSelect.addEventListener("change", () => {
      state.quickListId = els.quickListSelect.value === "" ? null : Number(els.quickListSelect.value);
    });
    els.quickDueBtn.addEventListener("click", () => {
      openDatePicker(state.quickDueDate, (iso) => {
        state.quickDueDate = iso;
        renderQuickMeta();
      });
    });

    // Task list interactions
    els.taskList.addEventListener("click", (e) => {
      const toggleBtn = e.target.closest("[data-toggle-task]");
      if (toggleBtn) {
        e.stopPropagation();
        handleToggleTask(Number(toggleBtn.dataset.toggleTask));
        return;
      }
      const delBtn = e.target.closest("[data-delete-task]");
      if (delBtn) {
        e.stopPropagation();
        handleDeleteTask(Number(delBtn.dataset.deleteTask));
        return;
      }
      const card = e.target.closest("[data-task-id]");
      if (card) {
        openTaskDetail(Number(card.dataset.taskId));
      }
    });

    // Detail inspector controls
    els.detailCloseBtn.addEventListener("click", closeTaskDetail);
    els.detailForm.addEventListener("submit", handleSaveDetail);
    els.detailCompleted.addEventListener("change", () => {
      els.detailCompletedText.textContent = els.detailCompleted.checked ? "Completed" : "Mark as completed";
    });
    els.detailPriorityGroup.addEventListener("click", (e) => {
      const btn = e.target.closest("[data-priority]");
      if (btn) setDetailPriority(Number(btn.dataset.priority));
    });
    els.detailCalendarBtn.addEventListener("click", () => {
      openDatePicker(els.detailDueInput.value.trim() || null, (iso) => {
        els.detailDueInput.value = iso || "";
        els.detailDueError.classList.add("hidden");
      });
    });
    els.detailForm.querySelectorAll("[data-due-preset]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const preset = btn.dataset.duePreset;
        if (preset === "today") els.detailDueInput.value = getTodayIso();
        else if (preset === "tomorrow") els.detailDueInput.value = offsetIso(1);
        else if (preset === "+7d") els.detailDueInput.value = offsetIso(7);
        else els.detailDueInput.value = "";
        els.detailDueError.classList.add("hidden");
      });
    });
    els.detailDeleteBtn.addEventListener("click", () => {
      if (state.selectedTaskId !== null) handleDeleteTask(state.selectedTaskId);
    });

    // Project modal
    els.projectForm.addEventListener("submit", handleProjectSubmit);
    els.projectColorSwatches.addEventListener("click", (e) => {
      const btn = e.target.closest("[data-swatch-color]");
      if (btn) {
        state.projectModalColor = btn.dataset.swatchColor;
        renderColorSwatches();
      }
    });

    // Calendar date picker
    els.calPrevBtn.addEventListener("click", () => {
      if (state.calMonth === 0) {
        state.calMonth = 11;
        state.calYear -= 1;
      } else {
        state.calMonth -= 1;
      }
      renderCalendar();
    });
    els.calNextBtn.addEventListener("click", () => {
      if (state.calMonth === 11) {
        state.calMonth = 0;
        state.calYear += 1;
      } else {
        state.calMonth += 1;
      }
      renderCalendar();
    });
    els.calendarGrid.addEventListener("click", (e) => {
      const btn = e.target.closest("[data-cal-date]");
      if (btn) chooseCalendarDate(btn.dataset.calDate);
    });
    els.datepickerModal.querySelectorAll("[data-cal-preset]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const preset = btn.dataset.calPreset;
        if (preset === "today") chooseCalendarDate(getTodayIso());
        else if (preset === "tomorrow") chooseCalendarDate(offsetIso(1));
        else if (preset === "+7d") chooseCalendarDate(offsetIso(7));
        else chooseCalendarDate(null);
      });
    });

    // Confirm modal
    els.confirmOkBtn.addEventListener("click", async () => {
      const cb = state.confirmCallback;
      state.confirmCallback = null;
      closeModal("confirm-modal");
      if (typeof cb === "function") await cb();
    });

    // Generic modal close triggers
    document.querySelectorAll("[data-close-modal]").forEach((btn) => {
      btn.addEventListener("click", () => closeModal(btn.dataset.closeModal));
    });
    document.querySelectorAll(".modal-backdrop").forEach((backdrop) => {
      backdrop.addEventListener("click", (e) => {
        if (e.target === backdrop) backdrop.classList.add("hidden");
      });
    });

    // Keyboard shortcuts
    document.addEventListener("keydown", (e) => {
      const tag = (document.activeElement?.tagName || "").toLowerCase();
      const isTyping = tag === "input" || tag === "textarea" || tag === "select";

      if (e.key === "Escape") {
        if (hasOpenModal() || !els.contextMenu.classList.contains("hidden")) {
          closeAllModals();
        } else if (state.selectedTaskId !== null) {
          closeTaskDetail();
        }
        return;
      }

      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        els.searchInput.focus();
        els.searchInput.select();
        return;
      }

      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "s" && state.selectedTaskId !== null) {
        e.preventDefault();
        els.detailForm.requestSubmit();
        return;
      }

      if (e.altKey && e.key.toLowerCase() === "d") {
        e.preventDefault();
        toggleTheme();
        return;
      }

      if (e.altKey && ["1", "2", "3", "4", "5"].includes(e.key)) {
        e.preventDefault();
        const idx = Number(e.key) - 1;
        if (SMART_VIEWS[idx]) selectView(SMART_VIEWS[idx].key, null);
        return;
      }

      if (!isTyping && !e.ctrlKey && !e.metaKey && !e.altKey && !hasOpenModal()) {
        if (e.key.toLowerCase() === "n") {
          e.preventDefault();
          els.quickTitleInput.focus();
        } else if (e.key === "/") {
          e.preventDefault();
          els.searchInput.focus();
        } else if (e.key === "?") {
          e.preventDefault();
          openModal("shortcuts-modal");
        }
      }
    });

    window.addEventListener("resize", updateMobileBackdrop);
  }

  // Initialize
  bindEvents();
  bootstrap();
})();


import React, { useEffect, useMemo, useState } from "react";
import "./App.css";

const API = (import.meta.env.VITE_API_URL || "http://127.0.0.1:8000").replace(/\/$/, "");

const formatDate = (value) =>
  value
    ? new Date(`${value}T00:00:00`).toLocaleDateString("en-IN", {
        day: "2-digit",
        month: "short",
        year: "numeric",
      })
    : "—";

function App() {
  const [page, setPage] = useState("Overview");
  const [employees, setEmployees] = useState([]);
  const [brands, setBrands] = useState([]);
  const [processes, setProcesses] = useState([]);
  const [pods, setPods] = useState([]);
  const [assignments, setAssignments] = useState([]);
  const [rules, setRules] = useState([]);
  const [holidays, setHolidays] = useState([]);
  const [roster, setRoster] = useState([]);
  const [dayStatusRows, setDayStatusRows] = useState([]);
  const [dayStatusEmployeeId, setDayStatusEmployeeId] = useState("");
  const [showDayStatus, setShowDayStatus] = useState(false);
  const [conflicts, setConflicts] = useState([]);
  const [summary, setSummary] = useState(null);
  const [leaves, setLeaves] = useState([]);

  const [month, setMonth] = useState("2026-12");
  const [brandFilter, setBrandFilter] = useState("");
  const [processFilter, setProcessFilter] = useState("");
  const [podFilter, setPodFilter] = useState("");

  const [searchTerm, setSearchTerm] = useState("");
  const [dateFilter, setDateFilter] = useState("");
  const [currentPage, setCurrentPage] = useState(1);
  const [pageSize, setPageSize] = useState(25);

  const [loading, setLoading] = useState(false);
  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  const [showEmployeeForm, setShowEmployeeForm] = useState(false);
  const [showLeaveForm, setShowLeaveForm] = useState(false);
  const [employeeForm, setEmployeeForm] = useState({
    employee_code: "",
    full_name: "",
    email: "",
    pod_id: "",
    weekly_off_day: "7",
  });
  const [savingEmployee, setSavingEmployee] = useState(false);
  const [editingEmployeeId, setEditingEmployeeId] = useState(0);
  const [editEmployeeForm, setEditEmployeeForm] = useState({
    employee_code: "",
    full_name: "",
    email: "",
    pod_id: "",
    weekly_off_day: "",
  });
  const [savingEmployeeEdit, setSavingEmployeeEdit] = useState(false);

  const [leaveForm, setLeaveForm] = useState({
  employee_id: "",
  start_date: "",
  end_date: "",
  leave_type: "annual",
  reason: "",
});

const [submittingLeave, setSubmittingLeave] = useState(false);

// Pod management
const [podForm, setPodForm] = useState({
  name: "",
  description: "",
  lead_employee_id: "",
});
const [savingPod, setSavingPod] = useState(false);

// Brand management
const [brandForm, setBrandForm] = useState({
  name: "",
  description: "",
});

// Process management
const [processForm, setProcessForm] = useState({
  brand_id: "",
  name: "",
  description: "",
});

// Employee-to-process assignments
const [assignmentForm, setAssignmentForm] = useState({
  employee_id: "",
  brand_id: "",
  process_id: "",
  is_primary: false,
});

// Operating rules
const [ruleForm, setRuleForm] = useState({
  process_id: "",
  operating_days: [1, 2, 3, 4, 5, 6, 7],
  minimum_staff: 1,
  shift_start: "09:00",
  shift_end: "18:00",
  allow_public_holidays: false,
  daily_minimum_staff_json: "{}",
});

// Holiday management
const [holidayForm, setHolidayForm] = useState({
  holiday_date: "",
  name: "",
  is_public_holiday: true,
});

// Manual roster reassignment
const [reassigningId, setReassigningId] = useState(null);
const [editingAssignmentId, setEditingAssignmentId] = useState(null);
const [assignmentEditForm, setAssignmentEditForm] = useState({ is_primary: false, preferred_weekly_offs: [], available_from: "", available_until: "" });
const [shiftDrafts, setShiftDrafts] = useState({});
const [coverageView, setCoverageView] = useState("brand");
const [impactForm, setImpactForm] = useState({ employee_id: "", unavailable_date: "" });
const [impactResult, setImpactResult] = useState(null);
const [impactLoading, setImpactLoading] = useState(false);

  const filteredProcesses = useMemo(
    () =>
      processes.filter(
        (process) =>
          !brandFilter || String(process.brand_id) === brandFilter
      ),
    [processes, brandFilter]
  );

  const filteredRoster = useMemo(
    () =>
      roster.filter((item) => {
        const brandMatches =
          !brandFilter || String(item.brand_id) === brandFilter;
        const processMatches =
          !processFilter || String(item.process_id) === processFilter;
        const podMatches =
          !podFilter || String(item.pod_id || "") === podFilter;

        return brandMatches && processMatches && podMatches;
      }),
    [roster, brandFilter, processFilter, podFilter]
  );


const searchedRoster = useMemo(() => {
  return filteredRoster.filter((item) => {
    const search = searchTerm.trim().toLowerCase();

    const employeeMatches =
      !search ||
      (item.employee_name || "").toLowerCase().includes(search) ||
      String(item.employee_id).includes(search);

    const dateMatches =
      !dateFilter || item.date === dateFilter;

    return employeeMatches && dateMatches;
  });
}, [filteredRoster, searchTerm, dateFilter]);

const totalPages = Math.max(
  1,
  Math.ceil(searchedRoster.length / pageSize)
);

const pageRoster = searchedRoster.slice(
  (currentPage - 1) * pageSize,
  currentPage * pageSize
);

function exportRosterCSV() {
  if (searchedRoster.length === 0) {
    setError("There are no roster records to export.");
    return;
  }

  const headers = [
    "Date",
    "Employee ID",
    "Employee Name",
    "Brand",
    "Process",
    "Shift Start",
    "Shift End",
    "Status",
    "Source",
  ];

  const rows = searchedRoster.map((item) => [
    item.date,
    item.employee_id,
    item.employee_name || "",
    brandName(item.brand_id),
    processName(item.process_id),
    item.shift_start || "",
    item.shift_end || "",
    item.status || "Scheduled",
    item.source || "generated",
  ]);

  const escapeCSV = (value) =>
    `"${String(value ?? "").replace(/"/g, '""')}"`;

  const csv = [headers, ...rows]
    .map((row) => row.map(escapeCSV).join(","))
    .join("\n");

  const blob = new Blob(["\uFEFF" + csv], {
    type: "text/csv;charset=utf-8;",
  });

  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");

  link.href = url;
  link.download = `roster-${month}.csv`;
  link.click();

  URL.revokeObjectURL(url);
  setNotice(`Exported ${searchedRoster.length} roster records.`);
}


  const brandName = (id) =>
    brands.find((brand) => brand.id === id)?.name || `Brand #${id}`;

  const processName = (id) =>
    processes.find((process) => process.id === id)?.name ||
    `Process #${id}`;


async function loadData() {
  setLoading(true);
  setError("");

  try {
    const [
      employeeResponse,
      brandResponse,
      processResponse,
      leaveResponse,
      podResponse,
      assignmentResponse,
      ruleResponse,
      holidayResponse,
    ] = await Promise.all([
      fetch(`${API}/employees/`),
      fetch(`${API}/brands/`),
      fetch(`${API}/processes/`),
      fetch(`${API}/leaves/`),
      fetch(`${API}/pods/`),
      fetch(`${API}/assignments/`),
      fetch(`${API}/operating-rules/`),
      fetch(`${API}/holidays/`),
    ]);

    if (
      !employeeResponse.ok ||
      !brandResponse.ok ||
      !processResponse.ok ||
      !leaveResponse.ok ||
      !podResponse.ok ||
      !assignmentResponse.ok ||
      !ruleResponse.ok ||
      !holidayResponse.ok
    ) {
      throw new Error("Unable to load dashboard data from the API.");
    }

    const [
      employeeData,
      brandData,
      processData,
      leaveData,
      podData,
      assignmentData,
      ruleData,
      holidayData,
    ] = await Promise.all([
      employeeResponse.json(),
      brandResponse.json(),
      processResponse.json(),
      leaveResponse.json(),
      podResponse.json(),
      assignmentResponse.json(),
      ruleResponse.json(),
      holidayResponse.json(),
    ]);

    setEmployees(employeeData);
    setBrands(brandData);
    setProcesses(processData);
    setLeaves(leaveData);
    setPods(podData);
    setAssignments(assignmentData);
    setRules(ruleData);
    setHolidays(holidayData);

  } catch (err) {
    setError(
      `${err.message} Make sure the FastAPI server is running on port 8000.`
    );
  } finally {
    setLoading(false);
  }
}


  async function generateRoster() {
    if (!month) {
      setError("Please select a month first.");
      return;
    }

    setGenerating(true);
    setError("");
    setNotice("");

    try {
      const [year, selectedMonth] = month.split("-").map(Number);

      const response = await fetch(`${API}/rosters/generate`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          year,
          month: selectedMonth,
          ...(brandFilter ? { brand_id: Number(brandFilter) } : {}),
          ...(processFilter ? { process_id: Number(processFilter) } : {}),
        }),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(
          typeof data.detail === "string"
            ? data.detail
            : "Roster generation failed."
        );
      }

      setRoster(data.roster || []);
      setConflicts(data.conflicts || []);
      setSummary(data);

      setNotice(
        `Roster generated successfully: ${data.total_assignments ?? 0} assignments and ${data.total_conflicts ?? 0} conflicts.`
      );
      setPage("Roster");
    } catch (err) {
      setError(err.message);
    } finally {
      setGenerating(false);
    }
  }

  async function addEmployee(event) {
    event.preventDefault();
    setSavingEmployee(true);
    setError("");
    setNotice("");

    try {
      const response = await fetch(`${API}/employees/`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          employee_code: employeeForm.employee_code,
          full_name: employeeForm.full_name,
          email: employeeForm.email || null,
          pod_id: employeeForm.pod_id ? Number(employeeForm.pod_id) : null,
          weekly_off_days: employeeForm.weekly_off_day ? [Number(employeeForm.weekly_off_day)] : [],
        }),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(
          typeof data.detail === "string"
            ? data.detail
            : "Could not create employee."
        );
      }

      setEmployeeForm({
        employee_code: "",
        full_name: "",
        email: "",
        pod_id: "",
        weekly_off_day: "7",
      });
      setShowEmployeeForm(false);
      setNotice(`${data.full_name} was added successfully.`);
      await loadData();
    } catch (err) {
      setError(err.message);
    } finally {
      setSavingEmployee(false);
    }
  }

async function postConfig(path, payload, successMessage) {
  setError("");
  setNotice("");
  try {
    const response = await fetch(`${API}${path}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || "Unable to save configuration.");
    setNotice(successMessage);
    await loadData();
    return data;
  } catch (err) {
    setError(err.message);
    return null;
  }
}

async function addBrand(event) {
  event.preventDefault();
  const saved = await postConfig("/brands/", brandForm, "Brand created successfully.");
  if (saved) setBrandForm({ name: "", description: "" });
}

async function addProcess(event) {
  event.preventDefault();
  const saved = await postConfig("/processes/", { ...processForm, brand_id: Number(processForm.brand_id) }, "Process created successfully.");
  if (saved) setProcessForm({ brand_id: "", name: "", description: "" });
}

async function addAssignment(event) {
  event.preventDefault();
  const saved = await postConfig("/assignments/", { ...assignmentForm, employee_id: Number(assignmentForm.employee_id), brand_id: Number(assignmentForm.brand_id), process_id: Number(assignmentForm.process_id) }, "Employee assignment created successfully.");
  if (saved) { setAssignmentForm({ employee_id: "", brand_id: "", process_id: "", is_primary: false }); await refreshValidation().catch(() => {}); }
}

async function saveOperatingRule(event) {
  event.preventDefault();
  let dailyMinimums;
  try { dailyMinimums = JSON.parse(ruleForm.daily_minimum_staff_json || "{}"); }
  catch { setError("Daily minimum staffing must be valid JSON, e.g. {\"6\": 2}."); return; }
  const payload = { ...ruleForm, daily_minimum_staff: dailyMinimums, process_id: Number(ruleForm.process_id), minimum_staff: Number(ruleForm.minimum_staff) };
  delete payload.daily_minimum_staff_json;
  const existing = rules.find((rule) => rule.process_id === payload.process_id);
  let response;
  try {
    response = await fetch(existing ? `${API}/operating-rules/${existing.id}` : `${API}/operating-rules/`, {
      method: existing ? "PATCH" : "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(existing ? Object.fromEntries(Object.entries(payload).filter(([key]) => key !== "process_id")) : payload),
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || "Unable to save operating rule.");
    setNotice(existing ? "Operating rule updated." : "Operating rule created.");
    await loadData();
    await refreshValidation();
  } catch (err) {
    setError(err.message);
  }
}

async function saveAssignmentEdit(id) {
  setError(""); setNotice("");
  try {
    const payload = { ...assignmentEditForm, available_from: assignmentEditForm.available_from || null, available_until: assignmentEditForm.available_until || null };
    const response = await fetch(`${API}/assignments/${id}`, { method: "PATCH", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) });
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || "Unable to update assignment.");
    setNotice("Employee assignment updated successfully.");
    setEditingAssignmentId(null);
    await loadData();
    await refreshValidation();
  } catch (err) { setError(err.message); }
}

async function removeAssignment(id) {
  if (!window.confirm("Remove this employee-to-process assignment?")) return;
  try {
    const response = await fetch(`${API}/assignments/${id}`, { method: "DELETE" });
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || "Unable to remove assignment.");
    setNotice("Assignment removed.");
    await loadData();
    await refreshValidation();
  } catch (err) { setError(err.message); }
}

async function updateEmployeeProfile(employeeId, payload) {
  try {
    const response = await fetch(`${API}/employees/${employeeId}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || "Unable to update employee.");
    setNotice("Employee profile updated.");
    await loadData();
  } catch (err) { setError(err.message); }
}

function startEmployeeEdit(employee) {
  setEditingEmployeeId(employee.id);
  setEditEmployeeForm({
    employee_code: employee.employee_code || "",
    full_name: employee.full_name || "",
    email: employee.email || "",
    pod_id: employee.pod_id ? String(employee.pod_id) : "",
    weekly_off_day: employee.weekly_off_days?.[0] ? String(employee.weekly_off_days[0]) : "",
  });
}

async function saveEmployeeEdit(event) {
  event.preventDefault();
  if (!editingEmployeeId) return;
  setSavingEmployeeEdit(true);
  setError("");
  setNotice("");
  try {
    const payload = {
      employee_code: editEmployeeForm.employee_code.trim(),
      full_name: editEmployeeForm.full_name.trim(),
      email: editEmployeeForm.email.trim() || null,
      pod_id: editEmployeeForm.pod_id ? Number(editEmployeeForm.pod_id) : null,
      weekly_off_days: editEmployeeForm.weekly_off_day ? [Number(editEmployeeForm.weekly_off_day)] : [],
    };
    const response = await fetch(`${API}/employees/${editingEmployeeId}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const data = await response.json();
    if (!response.ok) {
      const detail = typeof data.detail === "string" ? data.detail : "Unable to update employee.";
      throw new Error(detail);
    }
    setNotice("Employee details updated successfully.");
    setEditingEmployeeId(null);
    await loadData();
  } catch (err) {
    setError(err.message);
  } finally {
    setSavingEmployeeEdit(false);
  }
}

async function updatePodLead(podId, employeeId) {
  try {
    const response = await fetch(`${API}/pods/${podId}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ lead_employee_id: employeeId ? Number(employeeId) : null }),
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || "Unable to update pod lead.");
    setNotice("Pod lead updated.");
    await loadData();
  } catch (err) { setError(err.message); }
}

async function addHoliday(event) {
  event.preventDefault();
  const saved = await postConfig("/holidays/", holidayForm, "Holiday added successfully.");
  if (saved) setHolidayForm({ holiday_date: "", name: "", is_public_holiday: true });
}

async function addPod(event) {
  event.preventDefault();
  setSavingPod(true);
  setError("");
  setNotice("");
  try {
    const response = await fetch(`${API}/pods/`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        ...podForm,
        lead_employee_id: podForm.lead_employee_id ? Number(podForm.lead_employee_id) : null,
      }),
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || "Unable to create pod.");
    setPodForm({ name: "", description: "", lead_employee_id: "" });
    setNotice(`Pod ${data.name} created successfully.`);
    await loadData();
  } catch (err) {
    setError(err.message);
  } finally {
    setSavingPod(false);
  }
}

async function reassignRosterEntry(entry, employeeId) {
  if (!employeeId) return;
  setReassigningId(entry.id);
  setError("");
  setNotice("");
  try {
    const response = await fetch(`${API}/rosters/${entry.id}/employee`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ employee_id: Number(employeeId) }),
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || "Unable to reassign shift.");
    setNotice(`Shift reassigned to ${data.employee_name}.`);
    const [year, selectedMonth] = month.split("-").map(Number);
    const saved = await fetch(`${API}/rosters/?year=${year}&month=${selectedMonth}`);
    if (saved.ok) setRoster(await saved.json());
    await refreshValidation();
  } catch (err) {
    setError(err.message);
  } finally {
    setReassigningId(null);
  }
}

async function loadDayStatus() {
  if (!month || !dayStatusEmployeeId) {
    setError("Select an employee to view their monthly status.");
    return;
  }
  const [year, selectedMonth] = month.split("-").map(Number);
  try {
    const params = new URLSearchParams({ year: String(year), month: String(selectedMonth), employee_id: dayStatusEmployeeId });
    const response = await fetch(`${API}/rosters/day-status?${params.toString()}`);
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || "Unable to load employee day status.");
    setDayStatusRows(data);
    setShowDayStatus(true);
  } catch (err) { setError(err.message); }
}

async function loadSavedRoster() {
  if (!month) return;
  const [year, selectedMonth] = month.split("-").map(Number);
  try {
    const params = new URLSearchParams({ year: String(year), month: String(selectedMonth) });
    if (brandFilter) params.set("brand_id", brandFilter);
    if (processFilter) params.set("process_id", processFilter);
    const response = await fetch(`${API}/rosters/?${params.toString()}`);
    if (response.ok) setRoster(await response.json());
  } catch {
    // Keep the dashboard usable when the API is temporarily unavailable.
  }
}

async function addLeaveRequest(event) {
  event.preventDefault();
  setSubmittingLeave(true);
  setError("");
  setNotice("");

  try {
    const response = await fetch(`${API}/leaves/`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        ...leaveForm,
        employee_id: Number(leaveForm.employee_id),
        status: "pending",
      }),
    });

    const data = await response.json();

    if (!response.ok) {
      throw new Error(
        typeof data.detail === "string"
          ? data.detail
          : "Unable to submit leave request."
      );
    }

    setNotice("Leave request submitted successfully.");

    setLeaveForm({
      employee_id: "",
      start_date: "",
      end_date: "",
      leave_type: "annual",
      reason: "",
    });

    await loadData();
    await refreshValidation();
  } catch (err) {
    setError(err.message);
  } finally {
    setSubmittingLeave(false);
  }
}


async function updateLeaveStatus(leaveId, status) {
  setError("");
  setNotice("");

  try {
    const response = await fetch(
      `${API}/leaves/${leaveId}/status`,
      {
        method: "PATCH",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({ status }),
      }
    );

    const data = await response.json();

    if (!response.ok) {
      throw new Error(
        typeof data.detail === "string"
          ? data.detail
          : "Unable to update leave status."
      );
    }

    setNotice(
      `Leave request ${status} successfully.`
    );

    await loadData();
    await refreshValidation();
  } catch (err) {
    setError(err.message);
  }
}


  async function refreshValidation() {
    try {
      const [year, monthNumber] = month.split("-").map(Number);
      const params = new URLSearchParams({ year, month: monthNumber });
      const response = await fetch(`${API}/rosters/validate?${params.toString()}`);
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Unable to validate roster.");
      setConflicts(data.conflicts || []);
      setSummary((current) => ({ ...(current || {}), ...data, year, month: monthNumber }));
      return data;
    } catch (err) {
      setError(err.message);
      throw err;
    }
  }

  async function previewUnavailability(event) {
    event.preventDefault();
    if (!impactForm.employee_id || !impactForm.unavailable_date) {
      setError("Select an employee and an unavailable date.");
      return;
    }
    const [year, monthNumber] = month.split("-").map(Number);
    const params = new URLSearchParams({ year, month: monthNumber, employee_id: impactForm.employee_id, unavailable_date: impactForm.unavailable_date });
    setImpactLoading(true); setImpactResult(null); setError("");
    try {
      const response = await fetch(`${API}/rosters/impact-preview?${params.toString()}`);
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Impact preview failed.");
      setImpactResult(data);
    } catch (err) { setError(err.message); }
    finally { setImpactLoading(false); }
  }

  async function updateRosterShift(entry, draft) {
    try {
      const response = await fetch(`${API}/rosters/${entry.id}`, {
        method: "PATCH", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ shift_start: draft.shift_start, shift_end: draft.shift_end }),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Unable to update shift.");
      setNotice(data.message || "Shift updated.");
      await loadSavedRoster();
      await refreshValidation();
    } catch (err) { setError(err.message); }
  }

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect
    loadData();
  }, []);

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect
    setProcessFilter("");
  }, [brandFilter]);

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect
    loadSavedRoster();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [month, brandFilter, processFilter]);

  const activeEmployees = employees.filter(
    (employee) => employee.is_active
  ).length;

  const navigation = [
    { name: "Overview", icon: "▦", section: "WORKSPACE" },
    { name: "Roster", icon: "▤" },
    { name: "Coverage", icon: "▥" },
    { name: "Employees", icon: "♙" },
    { name: "Teams", icon: "◉" },
    { name: "Operations", icon: "⌘", section: "CONFIGURATION" },
    { name: "Conflicts", icon: "⚠" },
  ];

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand-logo">
          <div className="logo-mark">R</div>
          <div>
            <h2>RosterFlow</h2>
            <span>WORKFORCE INTELLIGENCE</span>
          </div>
        </div>

        <div className="workspace-label">MAIN MENU</div>

        <nav className="navigation">
          {navigation.map((item) => (
            <div key={item.name}>
              {item.section && (
                <p className="nav-section">{item.section}</p>
              )}
              <button
                className={`nav-item ${page === item.name ? "active" : ""}`}
                onClick={() => setPage(item.name)}
              >
                <span className="nav-icon">{item.icon}</span>
                {item.name}
                {item.name === "Conflicts" && conflicts.length > 0 && (
                  <span className="nav-count">{conflicts.length}</span>
                )}
              </button>
            </div>
          ))}
        </nav>

        <div className="sidebar-bottom">
          <div className="system-status">
            <span className="status-dot" />
            <div>
              <strong>System workspace</strong>
              <small>RosterFlow MVP</small>
            </div>
          </div>
          <p>Smart scheduling. Better operations.</p>
        </div>
      </aside>

      <main className="main-area">
        <header className="topbar">
          <div>
            <p className="breadcrumb">Workspace / {page}</p>
            <h1>{page}</h1>
          </div>

          <div className="topbar-actions">
            <div className="api-indicator">
              <span className="status-dot" />
              Roster workspace
            </div>
            <button className="icon-button" onClick={loadData} title="Refresh data">
              ↻
            </button>
            <div className="avatar">RF</div>
          </div>
        </header>

        <section className="page-content">
          {error && (
            <div className="alert error-alert">
              <strong>Something went wrong</strong>
              <span>{error}</span>
              <button onClick={() => setError("")}>×</button>
            </div>
          )}

          {notice && (
            <div className="alert success-alert">
              <span>✓</span>
              {notice}
              <button onClick={() => setNotice("")}>×</button>
            </div>
          )}

          {page === "Overview" && (
            <>
              <div className="welcome-row">
                <div>
                  <p className="eyebrow">WORKFORCE OVERVIEW</p>
                  <h2>Operations at a glance</h2>
                  <p className="muted">
                    Monitor your workforce and scheduling activity.
                  </p>
                </div>
                <button
                  className="primary-button"
                  onClick={() => setPage("Roster")}
                >
                  View roster <span>→</span>
                </button>
              </div>

              <div className="metrics-grid">
                <Metric
                  label="Total employees"
                  value={employees.length}
                  detail={`${activeEmployees} active employees`}
                  icon="♙"
                  color="blue"
                />
                <Metric
                  label="Active brands"
                  value={brands.filter((item) => item.is_active).length}
                  detail="Business units"
                  icon="◈"
                  color="purple"
                />
                <Metric
                  label="Processes"
                  value={processes.filter((item) => item.is_active).length}
                  detail="Configured workflows"
                  icon="⌘"
                  color="orange"
                />
                <Metric
                  label="Scheduled shifts"
                  value={summary?.total_assignments ?? "—"}
                  detail={summary ? "Latest generated roster" : "Generate a roster to begin"}
                  icon="▤"
                  color="green"
                />
              </div>

              <div className="dashboard-grid">
                <section className="panel activity-panel">
                  <div className="panel-heading">
                    <div>
                      <h3>Roster generation</h3>
                      <p>Generate a monthly workforce schedule.</p>
                    </div>
                    <span className="panel-icon">▤</span>
                  </div>

                  <div className="generation-form">
                    <label htmlFor="overview-month">Schedule month</label>
                    <input
                      id="overview-month"
                      type="month"
                      value={month}
                      onChange={(e) => setMonth(e.target.value)}
                    />
                    <button
                      className="primary-button full-button"
                      onClick={generateRoster}
                      disabled={generating}
                    >
                      {generating ? "Generating roster..." : "Generate monthly roster →"}
                    </button>
                  </div>

                  <div className="generation-note">
                    <span>ⓘ</span>
                    Scheduling uses configured operating rules, employee
                    assignments and approved leave.
                  </div>
                </section>

                <section className="panel">
                  <div className="panel-heading">
                    <div>
                      <h3>Coverage health</h3>
                      <p>Latest roster generation results.</p>
                    </div>
                    <span className="panel-icon warning-icon">⚠</span>
                  </div>

                  {summary ? (
                    <div className="coverage-summary">
                      <div className="coverage-number">
                        {summary.total_conflicts ?? 0}
                      </div>
                      <strong>Coverage conflicts</strong>
                      <p>
                        {summary.total_assignments ?? 0} shifts generated
                        for {summary.month}/{summary.year}.
                      </p>
                      <button
                        className="text-button"
                        onClick={() => setPage("Conflicts")}
                      >
                        Inspect conflicts →
                      </button>
                    </div>
                  ) : (
                    <div className="empty-state compact-empty">
                      <span className="empty-icon">◷</span>
                      <strong>No roster generated yet</strong>
                      <p>Generate a roster to view coverage health.</p>
                    </div>
                  )}
                </section>
              </div>

              <section className="panel">
                <div className="panel-heading">
                  <div>
                    <h3>Organization structure</h3>
                    <p>Brands and processes configured in the system.</p>
                  </div>
                  <button
                    className="text-button"
                    onClick={() => setPage("Operations")}
                  >
                    View operations →
                  </button>
                </div>
                {loading ? (
                  <p className="muted">Loading organization data...</p>
                ) : brands.length === 0 ? (
                  <Empty message="No brands have been configured." />
                ) : (
                  <div className="brand-grid">
                    {brands.map((brand) => {
                      const brandProcesses = processes.filter(
                        (process) => process.brand_id === brand.id
                      );
                      return (
                        <div className="brand-card" key={brand.id}>
                          <div className="brand-card-top">
                            <span className="brand-symbol">
                              {brand.name.charAt(0).toUpperCase()}
                            </span>
                            <span className="status-label">
                              {brand.is_active ? "Active" : "Inactive"}
                            </span>
                          </div>
                          <strong>{brand.name}</strong>
                          <p>{brand.description || "Business unit"}</p>
                          <span className="brand-process-count">
                            {brandProcesses.length} processes
                          </span>
                        </div>
                      );
                    })}
                  </div>
                )}
              </section>
            </>
          )}

          {page === "Roster" && (
            <>
              <div className="welcome-row">
                <div>
                  <p className="eyebrow">SCHEDULING WORKSPACE</p>
                  <h2>Monthly roster planner</h2>
                  <p className="muted">
                    Generate and review employee shift assignments.
                  </p>
                </div>
                <button
                  className="primary-button"
                  onClick={generateRoster}
                  disabled={generating}
                >
                  {generating ? "Generating..." : "↻ Generate roster"}
                </button>
              </div>

              <section className="panel filter-panel">
               
<div className="filter-group">
  <label htmlFor="roster-month">Month</label>
  <input
    id="roster-month"
    type="month"
    value={month}
    onChange={(e) => {
      setMonth(e.target.value);
      setCurrentPage(1);
    }}
  />
</div>

<div className="filter-group">
  <label htmlFor="brand-filter">Brand</label>
  <select
    id="brand-filter"
    value={brandFilter}
    onChange={(e) => {
      setBrandFilter(e.target.value);
      setCurrentPage(1);
    }}
  >
    <option value="">All brands</option>
    {brands.map((brand) => (
      <option key={brand.id} value={brand.id}>
        {brand.name}
      </option>
    ))}
  </select>
</div>

<div className="filter-group">
  <label htmlFor="process-filter">Process</label>
  <select
    id="process-filter"
    value={processFilter}
    onChange={(e) => {
      setProcessFilter(e.target.value);
      setCurrentPage(1);
    }}
  >
    <option value="">All processes</option>
    {filteredProcesses.map((process) => (
      <option key={process.id} value={process.id}>
        {process.name}
      </option>
    ))}
  </select>
</div>

<div className="filter-group">
  <label htmlFor="pod-filter">Operational pod</label>
  <select id="pod-filter" value={podFilter} onChange={(e) => { setPodFilter(e.target.value); setCurrentPage(1); }}>
    <option value="">All pods</option>
    {pods.map((pod) => <option key={pod.id} value={pod.id}>{pod.name}</option>)}
  </select>
</div>

<div className="filter-group">
  <label htmlFor="date-filter">Specific date</label>
  <input
    id="date-filter"
    type="date"
    value={dateFilter}
    onChange={(e) => {
      setDateFilter(e.target.value);
      setCurrentPage(1);
    }}
  />
</div>

<div className="filter-group">
  <label htmlFor="employee-search">Search employee</label>
  <input
    id="employee-search"
    type="search"
    placeholder="Name or employee ID..."
    value={searchTerm}
    onChange={(e) => {
      setSearchTerm(e.target.value);
      setCurrentPage(1);
    }}
  />
</div>

<button
  className="secondary-button filter-reset"
  onClick={() => {
    setBrandFilter("");
    setProcessFilter("");
    setPodFilter("");
    setDateFilter("");
    setSearchTerm("");
    setCurrentPage(1);
  }}
>
  Clear filters
</button>
</section>


              <section className="panel form-panel">
                <div className="panel-heading"><div><h3>Employee day-by-day view</h3><p>See working days, fixed weekly offs, public holidays and approved time off.</p></div></div>
                <div className="employee-form">
                  <div className="filter-group"><label>Employee</label><select value={dayStatusEmployeeId} onChange={(e) => setDayStatusEmployeeId(e.target.value)}><option value="">Select employee</option>{employees.filter((person) => person.is_active).map((person) => <option key={person.id} value={person.id}>{person.employee_code} — {person.full_name}</option>)}</select></div>
                  <button className="secondary-button" onClick={loadDayStatus}>Load employee month</button>
                </div>
                {showDayStatus && <div className="table-scroll"><table><thead><tr><th>Date</th><th>Day</th><th>Status</th><th>Assignments</th></tr></thead><tbody>{dayStatusRows.map((row) => <tr key={`${row.employee_id}-${row.date}`}><td>{formatDate(row.date)}</td><td>{new Date(`${row.date}T00:00:00`).toLocaleDateString("en-IN", { weekday: "short" })}</td><td><span className={`status-label ${row.status === "conflict" ? "inactive" : ""}`}>{row.status.replaceAll("_", " ")}</span></td><td>{row.assignments.length ? row.assignments.map((a) => `${a.brand_name} / ${a.process_name} (${a.shift_start.slice(0,5)}–${a.shift_end.slice(0,5)})`).join("; ") : row.holiday_name || "—"}</td></tr>)}</tbody></table></div>}
              </section>

              {summary && (
                <div className="roster-summary">
                  <span><strong>{summary.total_assignments}</strong> assignments</span>
                  <span><strong>{summary.total_conflicts}</strong> conflicts</span>
                  <span>{searchedRoster.length} matching records</span>
                </div>
              )}

              <section className="panel table-panel">
                
<div className="panel-heading">
  <div>
    <h3>Shift assignments</h3>
    <p>Generated employee schedule.</p>
  </div>

  <div className="table-actions">
    <span className="result-count">
      {searchedRoster.length} records
    </span>

    <button
      className="secondary-button"
      onClick={exportRosterCSV}
      disabled={searchedRoster.length === 0}
    >
      ↓ Export CSV
    </button>
  </div>
</div>

                {filteredRoster.length === 0 ? (
                  <Empty
                    message={
                      roster.length
                        ? "No assignments match these filters."
                        : "No roster available. Generate a monthly roster to see assignments."
                    }
                  />
                ) : (
                  
<div className="table-scroll">
  <table>
    <thead>
      <tr>
        <th>Date</th>
        <th>Employee</th>
        <th>Brand</th>
        <th>Process</th>
        <th>Shift</th>
        <th>Status</th>
        <th>Source</th>
        <th>Manual edit</th>
      </tr>
    </thead>

    <tbody>
      {pageRoster.map((item, index) => (
        <tr key={`${item.employee_id}-${item.date}-${item.process_id}-${index}`}>
          <td>{formatDate(item.date)}</td>
          <td>
            <strong>{item.employee_name || `Employee #${item.employee_id}`}</strong>
          </td>
          <td>{brandName(item.brand_id)}</td>
          <td>{processName(item.process_id)}</td>
          <td>
            {String(item.shift_start || "—").slice(0, 5)}
            {" – "}
            {String(item.shift_end || "—").slice(0, 5)}
          </td>
          <td>
            <span className="status-label">
              {item.status || "Scheduled"}
            </span>
          </td>
          <td><span className="status-label">{item.source || "generated"}</span></td>
          <td>
            <select aria-label={`Reassign ${item.employee_name}`} defaultValue="" disabled={reassigningId === item.id} onChange={(e) => reassignRosterEntry(item, e.target.value)}>
              <option value="">Reassign to...</option>
              {employees.filter((person) => person.is_active && person.id !== item.employee_id && assignments.some((a) => a.employee_id === person.id && a.brand_id === item.brand_id && a.process_id === item.process_id)).map((person) => <option key={person.id} value={person.id}>{person.full_name}</option>)}
            </select>
            <details className="shift-edit-details">
              <summary>Edit shift time</summary>
              <div className="shift-edit-controls">
                <input aria-label="Shift start" type="time" value={(shiftDrafts[item.id]?.shift_start || item.shift_start || "09:00").slice(0,5)} onChange={(e) => setShiftDrafts({ ...shiftDrafts, [item.id]: { shift_start: e.target.value, shift_end: (shiftDrafts[item.id]?.shift_end || item.shift_end || "18:00").slice(0,5) } })} />
                <input aria-label="Shift end" type="time" value={(shiftDrafts[item.id]?.shift_end || item.shift_end || "18:00").slice(0,5)} onChange={(e) => setShiftDrafts({ ...shiftDrafts, [item.id]: { shift_start: (shiftDrafts[item.id]?.shift_start || item.shift_start || "09:00").slice(0,5), shift_end: e.target.value } })} />
                <button className="secondary-button" type="button" onClick={() => updateRosterShift(item, shiftDrafts[item.id] || { shift_start: item.shift_start.slice(0,5), shift_end: item.shift_end.slice(0,5) })}>Save time</button>
              </div>
            </details>
          </td>
        </tr>
      ))}
    </tbody>
  </table>
</div>
)}

<div className="pagination">
  <div className="pagination-info">
    Showing{" "}
    {searchedRoster.length === 0
      ? 0
      : (currentPage - 1) * pageSize + 1}
    {" – "}
    {Math.min(currentPage * pageSize, searchedRoster.length)}
    {" of "}
    {searchedRoster.length} records
  </div>

  <div className="pagination-controls">
    <select
      aria-label="Records per page"
      value={pageSize}
      onChange={(e) => {
        setPageSize(Number(e.target.value));
        setCurrentPage(1);
      }}
    >
      <option value={25}>25 / page</option>
      <option value={50}>50 / page</option>
      <option value={100}>100 / page</option>
    </select>

    <button
      className="secondary-button"
      disabled={currentPage <= 1}
      onClick={() => setCurrentPage((page) => page - 1)}
    >
      Previous
    </button>

    <span className="page-indicator">
      {currentPage} / {totalPages}
    </span>

    <button
      className="secondary-button"
      disabled={currentPage >= totalPages}
      onClick={() => setCurrentPage((page) => page + 1)}
    >
      Next
    </button>
  </div>
</div>
</section>
            </>
          )}

          {page === "Coverage" && (
            <>
              <div className="welcome-row">
                <div><p className="eyebrow">STAKEHOLDER SCHEDULE VIEWS</p><h2>Coverage explorer</h2><p className="muted">Review staffing and detected coverage gaps by pod, brand or process for the selected month.</p></div>
                <button className="secondary-button" onClick={() => refreshValidation().catch(() => {})}>↻ Validate coverage</button>
              </div>
              <section className="panel form-panel">
                <div className="filter-group"><label>View schedules by</label><select value={coverageView} onChange={(e) => setCoverageView(e.target.value)}><option value="pod">Operational pod</option><option value="brand">Brand</option><option value="process">Process</option></select></div>
                <div className="muted">Month: {month}. Generate a roster first to populate daily coverage and gap counts.</div>
              </section>
              <div className="metrics-grid">
                <Metric label="Scheduled shifts" value={roster.length} icon="▤" color="blue" />
                <Metric label="Coverage gaps" value={conflicts.filter((c) => c.severity !== "warning").length} icon="⚠" color="orange" />
                <Metric label="Preference warnings" value={conflicts.filter((c) => c.severity === "warning").length} icon="◇" color="purple" />
              </div>
              <section className="panel table-panel">
                <div className="panel-heading"><div><h3>{coverageView === "pod" ? "Pod-wise schedules" : coverageView === "brand" ? "Brand-wise coverage" : "Process-wise coverage"}</h3><p>Staffing is calculated from saved roster entries and the latest validation results.</p></div></div>
                <div className="table-scroll"><table><thead><tr><th>{coverageView === "pod" ? "Pod / Lead" : coverageView === "brand" ? "Brand" : "Process"}</th><th>Employees</th><th>Scheduled shifts</th><th>Coverage gaps</th><th>Processes</th></tr></thead><tbody>
                  {(coverageView === "pod" ? pods.map((group) => { const members = employees.filter((e) => e.pod_id === group.id); const memberIds = new Set(members.map((e) => e.id)); const rows = roster.filter((r) => r.pod_id === group.id); const lead = employees.find((e) => e.id === group.lead_employee_id); const memberAssignments = assignments.filter((a) => memberIds.has(a.employee_id)); const memberProcessIds = new Set(memberAssignments.map((a) => a.process_id)); return { id: group.id, name: group.name, lead: lead?.full_name || "No lead", employees: members.length, shifts: rows.length, gaps: conflicts.filter((c) => c.severity !== "warning" && memberProcessIds.has(c.process_id)).length, processes: memberProcessIds.size }; }) : coverageView === "brand" ? brands.map((group) => { const rows = roster.filter((r) => r.brand_id === group.id); const processIds = processes.filter((p) => p.brand_id === group.id).map((p) => p.id); return { id: group.id, name: group.name, lead: "", employees: new Set(assignments.filter((a) => a.brand_id === group.id).map((a) => a.employee_id)).size, shifts: rows.length, gaps: conflicts.filter((c) => c.brand_id === group.id && c.severity !== "warning").length, processes: processIds.length }; }) : processes.map((group) => { const rows = roster.filter((r) => r.process_id === group.id); return { id: group.id, name: `${brandName(group.brand_id)} / ${group.name}`, lead: "", employees: new Set(assignments.filter((a) => a.process_id === group.id).map((a) => a.employee_id)).size, shifts: rows.length, gaps: conflicts.filter((c) => c.process_id === group.id && c.severity !== "warning").length, processes: 1 }; })).map((row) => <tr key={row.id}><td><strong>{row.name}</strong>{row.lead && <small className="muted">Lead: {row.lead}</small>}</td><td>{row.employees}</td><td>{row.shifts}</td><td><span className={`status-label ${row.gaps ? "inactive" : ""}`}>{row.gaps}</span></td><td>{row.processes}</td></tr>)}
                </tbody></table></div>
              </section>
              <section className="panel table-panel">
                <div className="panel-heading"><div><h3>Daily process coverage</h3><p>Shows required staffing compared with scheduled coverage on each operating day.</p></div></div>
                <div className="table-scroll"><table><thead><tr><th>Date</th><th>Brand</th><th>Process</th><th>Required</th><th>Assigned</th><th>Status</th></tr></thead><tbody>{(summary?.coverage || []).filter((row) => coverageView !== "brand" || !brandFilter || String(row.brand_id) === brandFilter).map((row, index) => <tr key={`${row.process_id}-${row.date}-${index}`}><td>{formatDate(row.date)}</td><td>{row.brand_name}</td><td>{row.process_name}</td><td>{row.required_staff}</td><td>{row.assigned_staff}</td><td><span className={`status-label ${row.status === "gap" ? "inactive" : ""}`}>{row.status}</span></td></tr>)}</tbody></table></div>
                {!(summary?.coverage || []).length && <Empty message="Generate a monthly roster to see daily process coverage." />}
              </section>
            </>
          )}

          {page === "Employees" && (
            <>
              <div className="welcome-row">
                <div>
                  <p className="eyebrow">PEOPLE MANAGEMENT</p>
                  <h2>Employee directory</h2>
                  <p className="muted">
                    Manage the employees available for roster allocation.
                  </p>
                </div>
                <button
                  className="primary-button"
                  onClick={() => setShowEmployeeForm(true)}
                >
                  + Add employee
                </button>
              </div>

              {showEmployeeForm && (
                <section className="panel form-panel">
                  <div className="panel-heading">
                    <div>
                      <h3>Add new employee</h3>
                      <p>Enter the employee's basic information.</p>
                    </div>
                    <button
                      className="icon-button"
                      onClick={() => setShowEmployeeForm(false)}
                    >
                      ×
                    </button>
                  </div>
                  <form onSubmit={addEmployee} className="employee-form">
                    <div className="filter-group">
                      <label>Employee code</label>
                      <input
                        required
                        maxLength="30"
                        value={employeeForm.employee_code}
                        onChange={(e) =>
                          setEmployeeForm({
                            ...employeeForm,
                            employee_code: e.target.value,
                          })
                        }
                        placeholder="e.g. RF037"
                      />
                    </div>
                    <div className="filter-group">
                      <label>Full name</label>
                      <input
                        required
                        maxLength="120"
                        value={employeeForm.full_name}
                        onChange={(e) =>
                          setEmployeeForm({
                            ...employeeForm,
                            full_name: e.target.value,
                          })
                        }
                        placeholder="Employee name"
                      />
                    </div>
                    <div className="filter-group">
                      <label>Email address</label>
                      <input
                        type="email"
                        value={employeeForm.email}
                        onChange={(e) =>
                          setEmployeeForm({
                            ...employeeForm,
                            email: e.target.value,
                          })
                        }
                        placeholder="name@example.com"
                      />
                    </div>
                    <div className="filter-group">
                      <label>Operational pod</label>
                      <select value={employeeForm.pod_id} onChange={(e) => setEmployeeForm({ ...employeeForm, pod_id: e.target.value })}>
                        <option value="">Unassigned</option>
                        {pods.filter((pod) => pod.is_active).map((pod) => <option key={pod.id} value={pod.id}>{pod.name}</option>)}
                      </select>
                    </div>
                    <div className="filter-group">
                      <label>Fixed weekly off</label>
                      <select value={employeeForm.weekly_off_day} onChange={(e) => setEmployeeForm({ ...employeeForm, weekly_off_day: e.target.value })}>
                        <option value="">No fixed day</option>
                        {["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday"].map((day, index) => <option key={day} value={index + 1}>{day}</option>)}
                      </select>
                    </div>
                    <div className="form-actions">
                      <button
                        type="button"
                        className="secondary-button"
                        onClick={() => setShowEmployeeForm(false)}
                      >
                        Cancel
                      </button>
                      <button
                        type="submit"
                        className="primary-button"
                        disabled={savingEmployee}
                      >
                        {savingEmployee ? "Saving..." : "Save employee"}
                      </button>
                    </div>
                  </form>
                </section>
              )}

              <div className="metrics-grid employee-metrics">
                <Metric label="Total employees" value={employees.length} icon="♙" color="blue" />
                <Metric label="Active employees" value={activeEmployees} icon="✓" color="green" />
                <Metric label="Inactive employees" value={employees.length - activeEmployees} icon="—" color="orange" />
              </div>
                  
<section className="panel form-panel">
  <div className="panel-heading">
    <div>
      <h3>Leave management</h3>
      <p>Submit and review employee leave requests.</p>
    </div>
    <button
      className="primary-button"
      onClick={() => setShowLeaveForm(!showLeaveForm)}
    >
      {showLeaveForm ? "Close form" : "+ Request leave"}
    </button>
  </div>

  {showLeaveForm && (
    <form onSubmit={addLeaveRequest} className="employee-form">
      <div className="filter-group">
        <label>Employee</label>
        <select
          required
          value={leaveForm.employee_id}
          onChange={(e) =>
            setLeaveForm({
              ...leaveForm,
              employee_id: e.target.value,
            })
          }
        >
          <option value="">Select employee</option>
          {employees.filter((employee) => employee.is_active).map((employee) => (
            <option key={employee.id} value={employee.id}>
              {employee.employee_code} — {employee.full_name}
            </option>
          ))}
        </select>
      </div>

      <div className="filter-group">
        <label>Leave type</label>
        <select
          value={leaveForm.leave_type}
          onChange={(e) =>
            setLeaveForm({
              ...leaveForm,
              leave_type: e.target.value,
            })
          }
        >
          <option value="annual">Annual leave</option>
          <option value="sick">Sick leave</option>
          <option value="personal">Personal leave</option>
          <option value="comp_off">Compensatory off</option>
        </select>
      </div>

      <div className="filter-group">
        <label>Start date</label>
        <input
          type="date"
          required
          value={leaveForm.start_date}
          onChange={(e) =>
            setLeaveForm({
              ...leaveForm,
              start_date: e.target.value,
            })
          }
        />
      </div>

      <div className="filter-group">
        <label>End date</label>
        <input
          type="date"
          required
          min={leaveForm.start_date || undefined}
          value={leaveForm.end_date}
          onChange={(e) =>
            setLeaveForm({
              ...leaveForm,
              end_date: e.target.value,
            })
          }
        />
      </div>

      <div className="filter-group">
        <label>Reason</label>
        <input
          value={leaveForm.reason}
          maxLength="500"
          onChange={(e) =>
            setLeaveForm({
              ...leaveForm,
              reason: e.target.value,
            })
          }
          placeholder="Reason for leave"
        />
      </div>

      <div className="form-actions">
        <button
          type="button"
          className="secondary-button"
          onClick={() => setShowLeaveForm(false)}
        >
          Cancel
        </button>
        <button
          type="submit"
          className="primary-button"
          disabled={submittingLeave}
        >
          {submittingLeave ? "Submitting..." : "Submit request"}
        </button>
      </div>
    </form>
  )}

  <div className="table-scroll">
    <table>
      <thead>
        <tr>
          <th>Employee</th>
          <th>Leave type</th>
          <th>Start date</th>
          <th>End date</th>
          <th>Status</th>
        </tr>
      </thead>
      <tbody>
        {leaves.map((leave) => {
          const employee = employees.find(
            (item) => item.id === leave.employee_id
          );

          return (
            <tr key={leave.id}>
              <td>{employee?.full_name || `Employee #${leave.employee_id}`}</td>
              <td>{leave.leave_type}</td>
              <td>{leave.start_date}</td>
              <td>{leave.end_date}</td>
              
<td>
  <div className="leave-actions">
    <span className={`status-label ${leave.status === "approved" ? "" : "inactive"}`}>
      {leave.status}
    </span>

    {leave.status === "pending" && (
      <>
        <button
          type="button"
          className="primary-button"
          onClick={() => updateLeaveStatus(leave.id, "approved")}
        >
          Approve
        </button>

        <button
          type="button"
          className="secondary-button"
          onClick={() => updateLeaveStatus(leave.id, "rejected")}
        >
          Reject
        </button>
      </>
    )}
  </div>
</td>
            </tr>
          );
        })}

        {leaves.length === 0 && (
          <tr>
            <td colSpan="5">No leave requests found.</td>
          </tr>
        )}
      </tbody>
    </table>
  </div>
</section>

              <section className="panel table-panel">
                <div className="panel-heading">
                  <div>
                    <h3>All employees</h3>
                    <p>Employee records registered in RosterFlow.</p>
                  </div>
                  <span className="result-count">{employees.length} employees</span>
                </div>
                {employees.length === 0 ? (
                  <Empty message="No employee records found." />
                ) : (
                  <div className="table-scroll">
                    <table>
                      <thead>
                        <tr>
                          <th>Employee code</th>
                          <th>Employee name</th>
                          <th>Email</th>
                          <th>Pod</th>
                          <th>Weekly off</th>
                          <th>Status</th>
                          <th>Action</th>
                        </tr>
                      </thead>
                      <tbody>
                        {employees.map((employee) => {
                          const isEditing = Number(editingEmployeeId) === Number(employee.id);
                          return (
                            <React.Fragment key={employee.id}>
                              <tr>
                                <td><strong>{employee.employee_code}</strong></td>
                                <td>{employee.full_name}</td>
                                <td>{employee.email || "—"}</td>
                                <td>
                                  <select aria-label={`Pod for ${employee.full_name}`} value={employee.pod_id || ""} onChange={(e) => updateEmployeeProfile(employee.id, { pod_id: e.target.value ? Number(e.target.value) : null })}>
                                    <option value="">Unassigned</option>
                                    {pods.map((pod) => <option key={pod.id} value={pod.id}>{pod.name}</option>)}
                                  </select>
                                </td>
                                <td>
                                  <select aria-label={`Weekly off for ${employee.full_name}`} value={(employee.weekly_off_days || [])[0] || ""} onChange={(e) => updateEmployeeProfile(employee.id, { weekly_off_days: e.target.value ? [Number(e.target.value)] : [] })}>
                                    <option value="">Flexible</option>
                                    {["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"].map((day, index) => <option key={day} value={index + 1}>{day}</option>)}
                                  </select>
                                </td>
                                <td>
                                  <span className={`status-label ${employee.is_active ? "" : "inactive"}`}>
                                    {employee.is_active ? "Active" : "Inactive"}
                                  </span>
                                </td>
                                <td className="employee-actions-cell">
                                  <div className="employee-action-buttons">
                                    <button type="button" className="secondary-button" onClick={() => isEditing ? setEditingEmployeeId(0) : startEmployeeEdit(employee)}>
                                      {isEditing ? "Close" : "Edit"}
                                    </button>
                                    {employee.is_active && (
                                      <button className="secondary-button" onClick={async () => {
                                        if (window.confirm(`Deactivate ${employee.full_name}?`)) {
                                          const r = await fetch(`${API}/employees/${employee.id}`, { method: "DELETE" });
                                          if (r.ok) { setNotice("Employee deactivated."); await loadData(); }
                                          else setError("Unable to deactivate employee.");
                                        }
                                      }}>Deactivate</button>
                                    )}
                                  </div>
                                </td>
                              </tr>
                              {isEditing && (
                                <tr>
                                  <td colSpan={7}>
                                    <form className="employee-edit-form" onSubmit={saveEmployeeEdit} style={{
                                      display: "grid",
                                      gridTemplateColumns: "repeat(auto-fit, minmax(210px, 1fr))",
                                      gap: "16px",
                                      padding: "20px",
                                      background: "#f8faff",
                                      borderRadius: "12px",
                                      minWidth: "0",
                                    }}>
                                      <h4 style={{ gridColumn: "1 / -1", margin: 0 }}>Edit employee details</h4>
                                      <label style={{ display: "grid", gap: "7px" }}>Employee code
                                        <input required maxLength="30" value={editEmployeeForm.employee_code} onChange={(e) => setEditEmployeeForm({ ...editEmployeeForm, employee_code: e.target.value })} />
                                      </label>
                                      <label style={{ display: "grid", gap: "7px" }}>Full name
                                        <input required maxLength="120" value={editEmployeeForm.full_name} onChange={(e) => setEditEmployeeForm({ ...editEmployeeForm, full_name: e.target.value })} />
                                      </label>
                                      <label style={{ display: "grid", gap: "7px" }}>Email address
                                        <input type="email" value={editEmployeeForm.email} onChange={(e) => setEditEmployeeForm({ ...editEmployeeForm, email: e.target.value })} />
                                      </label>
                                      <label style={{ display: "grid", gap: "7px" }}>Operational pod
                                        <select value={editEmployeeForm.pod_id} onChange={(e) => setEditEmployeeForm({ ...editEmployeeForm, pod_id: e.target.value })}>
                                          <option value="">Unassigned</option>
                                          {pods.map((pod) => <option key={pod.id} value={pod.id}>{pod.name}</option>)}
                                        </select>
                                      </label>
                                      <label style={{ display: "grid", gap: "7px" }}>Weekly off
                                        <select value={editEmployeeForm.weekly_off_day} onChange={(e) => setEditEmployeeForm({ ...editEmployeeForm, weekly_off_day: e.target.value })}>
                                          <option value="">Flexible</option>
                                          {["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"].map((day, index) => <option key={day} value={index + 1}>{day}</option>)}
                                        </select>
                                      </label>
                                      <div style={{ display: "flex", alignItems: "end", gap: "10px" }}>
                                        <button className="primary-button" type="submit" disabled={savingEmployeeEdit}>
                                          {savingEmployeeEdit ? "Saving..." : "Save changes"}
                                        </button>
                                        <button className="secondary-button" type="button" onClick={() => setEditingEmployeeId(0)}>Cancel</button>
                                      </div>
                                    </form>
                                  </td>
                                </tr>
                              )}
                            </React.Fragment>
                          );
                        })}
                      </tbody>
                    </table>
                  </div>
                )}
              </section>
            </>
          )}

          {page === "Teams" && (
            <>
              <div className="welcome-row">
                <div>
                  <p className="eyebrow">ORGANIZATION MANAGEMENT</p>
                  <h2>Operational pods</h2>
                  <p className="muted">Group employees under pod leads and review team schedules.</p>
                </div>
                <button className="secondary-button" onClick={loadData}>↻ Refresh</button>
              </div>
              <section className="panel form-panel">
                <div className="panel-heading"><div><h3>Create a pod</h3><p>Assign an active employee as its pod lead.</p></div></div>
                <form className="employee-form" onSubmit={addPod}>
                  <div className="filter-group"><label>Pod name</label><input required value={podForm.name} onChange={(e) => setPodForm({ ...podForm, name: e.target.value })} placeholder="e.g. Central Operations" /></div>
                  <div className="filter-group"><label>Description</label><input value={podForm.description} onChange={(e) => setPodForm({ ...podForm, description: e.target.value })} placeholder="Team responsibilities" /></div>
                  <div className="filter-group"><label>Pod lead</label><select value={podForm.lead_employee_id} onChange={(e) => setPodForm({ ...podForm, lead_employee_id: e.target.value })}><option value="">Select lead (optional)</option>{employees.filter((person) => person.is_active).map((person) => <option key={person.id} value={person.id}>{person.full_name}</option>)}</select></div>
                  <div className="form-actions"><button className="primary-button" disabled={savingPod}>{savingPod ? "Saving..." : "Create pod"}</button></div>
                </form>
              </section>
              <div className="metrics-grid"><Metric label="Operational pods" value={pods.filter((pod) => pod.is_active).length} icon="◉" color="blue" /><Metric label="Employees assigned" value={employees.filter((person) => person.pod_id).length} icon="♙" color="green" /><Metric label="Unassigned employees" value={employees.filter((person) => !person.pod_id && person.is_active).length} icon="—" color="orange" /></div>
              {pods.map((pod) => {
                const members = employees.filter((person) => person.pod_id === pod.id);
                return <section className="panel operation-panel" key={pod.id}><div className="operation-brand-heading"><span className="brand-symbol">{pod.name.charAt(0)}</span><div><h3>{pod.name}</h3><p>{pod.description || "Operational pod"}</p><select aria-label={`Lead for ${pod.name}`} value={pod.lead_employee_id || ""} onChange={(e) => updatePodLead(pod.id, e.target.value)}><option value="">No lead assigned</option>{employees.filter((person) => person.is_active).map((person) => <option key={person.id} value={person.id}>{person.full_name}</option>)}</select></div><span className="status-label">{members.length} members</span></div><div className="process-list">{members.map((person) => <div className="process-row" key={person.id}><div><strong>{person.full_name}</strong><p>{person.employee_code} · Weekly off: {(person.weekly_off_days || []).map((day) => ["","Mon","Tue","Wed","Thu","Fri","Sat","Sun"][day]).join(", ") || "Flexible"}</p></div><span className="status-label">{person.is_active ? "Active" : "Inactive"}</span></div>)}</div></section>;
              })}
            </>
          )}

          {page === "Operations" && (
            <>
              <div className="welcome-row">
                <div>
                  <p className="eyebrow">BUSINESS CONFIGURATION</p>
                  <h2>Brands & processes</h2>
                  <p className="muted">
                    Review the operational structure used by the scheduler.
                  </p>
                </div>
                <button className="secondary-button" onClick={loadData}>
                  ↻ Refresh data
                </button>
              </div>

              <div className="dashboard-grid">
                <section className="panel form-panel">
                  <div className="panel-heading"><div><h3>Add brand</h3><p>Create a client/business unit.</p></div></div>
                  <form className="employee-form" onSubmit={addBrand}>
                    <div className="filter-group"><label>Brand name</label><input required value={brandForm.name} onChange={(e) => setBrandForm({ ...brandForm, name: e.target.value })} /></div>
                    <div className="filter-group"><label>Description</label><input value={brandForm.description} onChange={(e) => setBrandForm({ ...brandForm, description: e.target.value })} /></div>
                    <button className="primary-button">Add brand</button>
                  </form>
                </section>
                <section className="panel form-panel">
                  <div className="panel-heading"><div><h3>Add process</h3><p>Create a process under a brand.</p></div></div>
                  <form className="employee-form" onSubmit={addProcess}>
                    <div className="filter-group"><label>Brand</label><select required value={processForm.brand_id} onChange={(e) => setProcessForm({ ...processForm, brand_id: e.target.value })}><option value="">Select brand</option>{brands.map((brand) => <option key={brand.id} value={brand.id}>{brand.name}</option>)}</select></div>
                    <div className="filter-group"><label>Process name</label><input required value={processForm.name} onChange={(e) => setProcessForm({ ...processForm, name: e.target.value })} /></div>
                    <div className="filter-group"><label>Description</label><input value={processForm.description} onChange={(e) => setProcessForm({ ...processForm, description: e.target.value })} /></div>
                    <button className="primary-button">Add process</button>
                  </form>
                </section>
              </div>
              <section className="panel form-panel">
                <div className="panel-heading"><div><h3>Allocate employee to process</h3><p>Manage resource assignments without code changes.</p></div></div>
                <form className="employee-form" onSubmit={addAssignment}>
                  <div className="filter-group"><label>Employee</label><select required value={assignmentForm.employee_id} onChange={(e) => setAssignmentForm({ ...assignmentForm, employee_id: e.target.value })}><option value="">Select employee</option>{employees.filter((e) => e.is_active).map((e) => <option key={e.id} value={e.id}>{e.employee_code} — {e.full_name}</option>)}</select></div>
                  <div className="filter-group"><label>Brand</label><select required value={assignmentForm.brand_id} onChange={(e) => setAssignmentForm({ ...assignmentForm, brand_id: e.target.value, process_id: "" })}><option value="">Select brand</option>{brands.map((b) => <option key={b.id} value={b.id}>{b.name}</option>)}</select></div>
                  <div className="filter-group"><label>Process</label><select required value={assignmentForm.process_id} onChange={(e) => setAssignmentForm({ ...assignmentForm, process_id: e.target.value })}><option value="">Select process</option>{processes.filter((p) => String(p.brand_id) === assignmentForm.brand_id).map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}</select></div>
                  <label><input type="checkbox" checked={assignmentForm.is_primary} onChange={(e) => setAssignmentForm({ ...assignmentForm, is_primary: e.target.checked })} /> Primary assignment</label>
                  <button className="primary-button">Save assignment</button>
                </form>
                <div className="table-scroll"><table><thead><tr><th>Employee</th><th>Brand</th><th>Process</th><th>Type</th><th>Action</th></tr></thead><tbody>{assignments.map((a) => <tr key={a.id}><td>{employees.find((e) => e.id === a.employee_id)?.full_name || `#${a.employee_id}`}</td><td>{brandName(a.brand_id)}</td><td>{processName(a.process_id)}</td><td>{a.is_primary ? "Primary" : "Shared"}</td><td><div className="assignment-actions"><button className="secondary-button" onClick={() => { setEditingAssignmentId(editingAssignmentId === a.id ? null : a.id); setAssignmentEditForm({ is_primary: a.is_primary, preferred_weekly_offs: a.preferred_weekly_offs || [], available_from: a.available_from || "", available_until: a.available_until || "" }); }}>{editingAssignmentId === a.id ? "Close" : "Edit"}</button><button className="secondary-button" onClick={() => removeAssignment(a.id)}>Remove</button></div>{editingAssignmentId === a.id && <div className="assignment-edit-form"><label><input type="checkbox" checked={assignmentEditForm.is_primary} onChange={(e) => setAssignmentEditForm({ ...assignmentEditForm, is_primary: e.target.checked })} /> Primary assignment</label><label>Preferred weekly offs<select multiple value={assignmentEditForm.preferred_weekly_offs.map(String)} onChange={(e) => setAssignmentEditForm({ ...assignmentEditForm, preferred_weekly_offs: Array.from(e.target.selectedOptions).map((option) => Number(option.value)) })}>{["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday"].map((day,index) => <option key={day} value={index+1}>{day}</option>)}</select></label><label>Available from<input type="date" value={assignmentEditForm.available_from} onChange={(e) => setAssignmentEditForm({ ...assignmentEditForm, available_from: e.target.value })} /></label><label>Available until<input type="date" value={assignmentEditForm.available_until} onChange={(e) => setAssignmentEditForm({ ...assignmentEditForm, available_until: e.target.value })} /></label><button className="primary-button" onClick={() => saveAssignmentEdit(a.id)}>Save changes</button></div>}</td></tr>)}</tbody></table></div>
              </section>
              <section className="panel form-panel">
                <div className="panel-heading"><div><h3>Operating calendar and coverage</h3><p>Set operating weekdays, minimum staffing and shift timings per process.</p></div></div>
                <form className="employee-form" onSubmit={saveOperatingRule}>
                  <div className="filter-group"><label>Process</label><select required value={ruleForm.process_id} onChange={(e) => { const id = Number(e.target.value); const existing = rules.find((r) => r.process_id === id); setRuleForm(existing ? { process_id: String(id), operating_days: existing.operating_days, minimum_staff: existing.minimum_staff, shift_start: existing.shift_start, shift_end: existing.shift_end, allow_public_holidays: existing.allow_public_holidays, daily_minimum_staff_json: JSON.stringify(existing.daily_minimum_staff || {}) } : { ...ruleForm, process_id: e.target.value }); }}><option value="">Select process</option>{processes.map((p) => <option key={p.id} value={p.id}>{brandName(p.brand_id)} — {p.name}</option>)}</select></div>
                  <div className="filter-group"><label>Minimum staff</label><input type="number" min="1" required value={ruleForm.minimum_staff} onChange={(e) => setRuleForm({ ...ruleForm, minimum_staff: e.target.value })} /></div>
                  <div className="filter-group"><label>Shift start</label><input type="time" required value={ruleForm.shift_start} onChange={(e) => setRuleForm({ ...ruleForm, shift_start: e.target.value })} /></div>
                  <div className="filter-group"><label>Shift end</label><input type="time" required value={ruleForm.shift_end} onChange={(e) => setRuleForm({ ...ruleForm, shift_end: e.target.value })} /></div>
                  <div className="filter-group"><label>Operating weekdays (Mon=1 … Sun=7)</label><input value={ruleForm.operating_days.join(",")} onChange={(e) => setRuleForm({ ...ruleForm, operating_days: e.target.value.split(",").map((v) => Number(v.trim())).filter((v) => v >= 1 && v <= 7) })} /></div>
                  <div className="filter-group"><label>Weekday staffing overrides (JSON)</label><input value={ruleForm.daily_minimum_staff_json} onChange={(e) => setRuleForm({ ...ruleForm, daily_minimum_staff_json: e.target.value })} placeholder='{"6": 2, "7": 2}' /><small>Optional: ISO weekday 1=Mon through 7=Sun. Leave as {} for the standard minimum.</small></div>
                  <label><input type="checkbox" checked={ruleForm.allow_public_holidays} onChange={(e) => setRuleForm({ ...ruleForm, allow_public_holidays: e.target.checked })} /> Operate on public holidays</label>
                  <button className="primary-button">Save operating rule</button>
                </form>
                <div className="muted">{rules.length} process operating rules configured.</div>
              </section>

              <section className="panel form-panel">
                <div className="panel-heading"><div><h3>Public holiday calendar</h3><p>Register holidays used by process operating rules.</p></div></div>
                <form className="employee-form" onSubmit={addHoliday}>
                  <div className="filter-group"><label>Date</label><input type="date" required value={holidayForm.holiday_date} onChange={(e) => setHolidayForm({ ...holidayForm, holiday_date: e.target.value })} /></div>
                  <div className="filter-group"><label>Holiday name</label><input required value={holidayForm.name} onChange={(e) => setHolidayForm({ ...holidayForm, name: e.target.value })} /></div>
                  <label><input type="checkbox" checked={holidayForm.is_public_holiday} onChange={(e) => setHolidayForm({ ...holidayForm, is_public_holiday: e.target.checked })} /> Public holiday</label>
                  <button className="primary-button">Add holiday</button>
                </form>
                <div className="muted">{holidays.length} holidays configured.</div>
              </section>

              {brands.map((brand) => {
                const brandProcesses = processes.filter(
                  (process) => process.brand_id === brand.id
                );
                return (
                  <section className="panel operation-panel" key={brand.id}>
                    <div className="operation-brand-heading">
                      <span className="brand-symbol">
                        {brand.name.charAt(0).toUpperCase()}
                      </span>
                      <div>
                        <h3>{brand.name}</h3>
                        <p>{brand.description || "Business unit"}</p>
                      </div>
                      <span className="status-label">
                        {brand.is_active ? "Active" : "Inactive"}
                      </span>
                    </div>
                    <div className="process-list">
                      {brandProcesses.length === 0 ? (
                        <p className="muted">No processes configured.</p>
                      ) : (
                        brandProcesses.map((process) => (
                          <div className="process-row" key={process.id}>
                            <div>
                              <strong>{process.name}</strong>
                              <p>{process.description || "Operational process"}</p>
                            </div>
                            <span className="status-label">
                              {process.is_active ? "Active" : "Inactive"}
                            </span>
                          </div>
                        ))
                      )}
                    </div>
                  </section>
                );
              })}
            </>
          )}

          {page === "Conflicts" && (
            <>
              <div className="welcome-row">
                <div>
                  <p className="eyebrow">SCHEDULING VALIDATION</p>
                  <h2>Coverage conflict centre</h2>
                  <p className="muted">
                    Review staffing shortages identified by the scheduler.
                  </p>
                </div>
                <button
                  className="secondary-button"
                  onClick={() => setPage("Roster")}
                >
                  View roster →
                </button>
              </div>

              <div className="metrics-grid">
                <Metric
                  label="Critical conflicts"
                  value={summary?.critical_conflicts ?? conflicts.filter((item) => item.severity !== "warning").length}
                  icon="⚠"
                  color="orange"
                />
                <Metric
                  label="Preference warnings"
                  value={summary?.warnings ?? conflicts.filter((item) => item.severity === "warning").length}
                  icon="◇"
                  color="purple"
                />
                <Metric
                  label="Scheduled assignments"
                  value={summary?.total_assignments ?? "—"}
                  icon="▤"
                  color="blue"
                />
              </div>

              <section className="panel form-panel">
                <div className="panel-heading"><div><h3>What-if: employee unavailable</h3><p>Preview the coverage impact for one day without changing saved roster data.</p></div></div>
                <form className="employee-form" onSubmit={previewUnavailability}>
                  <div className="filter-group"><label>Employee</label><select required value={impactForm.employee_id} onChange={(e) => setImpactForm({ ...impactForm, employee_id: e.target.value })}><option value="">Select employee</option>{employees.filter((e) => e.is_active).map((e) => <option key={e.id} value={e.id}>{e.employee_code} — {e.full_name}</option>)}</select></div>
                  <div className="filter-group"><label>Unavailable date</label><input type="date" required value={impactForm.unavailable_date} onChange={(e) => setImpactForm({ ...impactForm, unavailable_date: e.target.value })} /></div>
                  <button className="primary-button" disabled={impactLoading}>{impactLoading ? "Checking impact..." : "Preview impact"}</button>
                </form>
                {impactResult && <div className="impact-result"><strong>{impactResult.message}</strong><p>{impactResult.critical_conflicts} critical issues · {impactResult.warnings} preference warnings</p>{impactResult.conflicts.length ? <div className="conflict-list">{impactResult.conflicts.map((item, index) => <div className="conflict-card" key={index}><span className="conflict-icon">!</span><div className="conflict-content"><strong>{item.process_name || item.type}</strong><p>{item.message}</p><div className="conflict-meta"><span>{formatDate(item.date)}</span><span>{item.brand_name || ""}</span></div></div></div>)}</div> : <p className="muted">No coverage gap was created for this date.</p>}</div>}
              </section>

              <section className="panel table-panel">
                <div className="panel-heading">
                  <div>
                    <h3>Detected issues</h3>
                    <p>Coverage gaps from the latest generated roster.</p>
                  </div>
                  <span className="result-count">{conflicts.length} issues</span>
                </div>
                {conflicts.length === 0 ? (
                  <Empty
                    message={
                      summary
                        ? "No conflicts were returned by the latest generation."
                        : "Generate a roster first to detect staffing conflicts."
                    }
                  />
                ) : (
                  <div className="conflict-list">
                    {conflicts.map((conflict, index) => (
                      <div className="conflict-card" key={index}>
                        <span className="conflict-icon">!</span>
                        <div className="conflict-content">
                          <strong>{conflict.severity === "warning" ? "Preference warning" : (conflict.type || "Scheduling conflict")}</strong>
                          <p>{conflict.message || "Staffing issue detected."}</p>
                          <div className="conflict-meta">
                            <span>{formatDate(conflict.date)}</span>
                            <span>{conflict.brand_name || ""} · {conflict.process_name || processName(conflict.process_id)}</span>
                          </div>
                        </div>
                        <div className="shortage-value">
                          <strong>{conflict.shortage ?? "—"}</strong>
                          <small>shortage</small>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </section>
            </>
          )}

          <footer className="footer">
            <span>RosterFlow · Smart Workforce Management</span>
            <span>Development workspace</span>
          </footer>
        </section>
      </main>
    </div>
  );
}

function Metric({ label, value, detail, icon, color }) {
  return (
    <div className="metric-card">
      <div className={`metric-icon ${color}`}>{icon}</div>
      <p>{label}</p>
      <h2>{value}</h2>
      <span>{detail || "Live system data"}</span>
    </div>
  );
}

function Empty({ message }) {
  return (
    <div className="empty-state">
      <span className="empty-icon">▤</span>
      <strong>Nothing to display</strong>
      <p>{message}</p>
    </div>
  );
}

export default App;

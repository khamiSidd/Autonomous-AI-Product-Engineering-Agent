import { useCallback, useEffect, useMemo, useState, type FormEvent, type ReactNode } from "react";
import {
  Activity, AlertCircle, ArrowLeft, ArrowUpRight, BookOpen, Bot, BriefcaseBusiness,
  Check, CheckCircle2, ChevronRight, CircleDot, Clock3, Code2, FileText, Filter,
  Gauge, GitPullRequestArrow, LayoutDashboard, LoaderCircle, Layers3, MessageCircle,
  Plus, Search, Send, Settings2, ShieldCheck, Sparkles, X, Zap, LogOut, Users, LockKeyhole
} from "lucide-react";
import { request } from "./api";
import type { ApiConfig, AuthResponse, AuthUser, Issue, IssueDetail, IssueListResponse, WorkspaceUserCreate } from "./types";

type View = "overview" | "issues" | "product" | "knowledge";
const envApiUrl = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

const categoryLabel = (category?: string | null) => {
  if (!category) return "Unclassified";
  const labels: Record<string, string> = {
    bug: "Bug", new_feature: "New feature", enhancement: "Enhancement",
    configuration_operational: "Operations", duplicate: "Duplicate"
  };
  return labels[category] || category.replaceAll("_", " ");
};
const dateLabel = (value?: string) => {
  if (!value) return "—";
  const date = new Date(value);
  return Number.isNaN(date.getTime())
    ? "—"
    : new Intl.DateTimeFormat(undefined, { month: "short", day: "numeric", hour: "numeric", minute: "2-digit" }).format(date);
};
const shortId = (value: string) => value.slice(0, 8).toUpperCase();
const titleCase = (value: string) => value.replaceAll("_", " ").replace(/\b\w/g, (char) => char.toUpperCase());

function StatusPill({ value }: { value: string }) {
  const tone = value.includes("passed") || value === "approved" || value === "done" || value === "classified"
    ? "green" : value.includes("review") || value === "blocked" || value === "needs_changes"
      ? "amber" : value.includes("failed") || value === "rejected" ? "red" : "slate";
  return <span className={"status-pill " + tone}><span className="status-dot" />{value.replaceAll("_", " ")}</span>;
}

function CategoryPill({ value }: { value?: string | null }) {
  const tone = value === "bug" ? "rose" : value === "new_feature" ? "blue" : value === "enhancement" ? "violet" : "slate";
  return <span className={"category-pill " + tone}>{categoryLabel(value)}</span>;
}

function MetricCard({ label, value, note, icon: Icon, tone }: {
  label: string; value: number | string; note: string; icon: any; tone: string;
}) {
  return <div className="metric-card">
    <div className="metric-top"><span className={"metric-icon " + tone}><Icon size={18} /></span><span className="metric-note">{note}</span></div>
    <div className="metric-value">{value}</div><div className="metric-label">{label}</div>
  </div>;
}

function EmptyState({ icon: Icon, title, text, action }: {
  icon: any; title: string; text: string; action?: ReactNode;
}) {
  return <div className="empty-state"><div className="empty-icon"><Icon size={22} /></div><h3>{title}</h3><p>{text}</p>{action}</div>;
}

function IssueRow({ issue, onClick }: { issue: Issue; onClick: () => void }) {
  return <button className="issue-row" onClick={onClick}>
    <span className="issue-row-icon"><FileText size={17} /></span>
    <span className="issue-row-main">
      <span className="issue-row-title">{issue.description}</span>
      <span className="issue-row-meta">#{shortId(issue.issue_id)} <span>·</span> Updated {dateLabel(issue.updated_at)}</span>
    </span>
    <span className="issue-row-tags"><CategoryPill value={issue.classification?.category} /><StatusPill value={issue.status} /></span>
    <ChevronRight size={16} className="row-chevron" />
  </button>;
}

function App() {
  const [view, setView] = useState<View>("overview");
  const [accessToken, setAccessToken] = useState(() => localStorage.getItem("orbit_access_token") || "");
  const [currentUser, setCurrentUser] = useState<AuthUser | null>(null);
  const [authReady, setAuthReady] = useState(false);
  const [bootstrapNeeded, setBootstrapNeeded] = useState(false);
  const [authForm, setAuthForm] = useState({ full_name: "", email: "", password: "" });
  const [authSubmitting, setAuthSubmitting] = useState(false);
  const [authError, setAuthError] = useState("");
  const [workspaceUsers, setWorkspaceUsers] = useState<AuthUser[]>([]);
  const [newUser, setNewUser] = useState<WorkspaceUserCreate>({ full_name: "", email: "", password: "", role: "requester" });
  const [userSubmitting, setUserSubmitting] = useState(false);
  const [issues, setIssues] = useState<Issue[]>([]);
  const [totalIssues, setTotalIssues] = useState(0);
  const [selectedIssueId, setSelectedIssueId] = useState<string | null>(null);
  const [productIssueId, setProductIssueId] = useState<string | null>(null);
  const [detail, setDetail] = useState<IssueDetail | null>(null);
  const [management, setManagement] = useState<any>(null);
  const [knowledgeResults, setKnowledgeResults] = useState<any[]>([]);
  const [knowledgeQuery, setKnowledgeQuery] = useState("");
  const [knowledgeAddOpen, setKnowledgeAddOpen] = useState(false);
  const [knowledgeForm, setKnowledgeForm] = useState({ title: "", content: "", source_type: "product_document", source_id: "", version: "", entity_key: "" });
  const [conflictResolvedBy, setConflictResolvedBy] = useState("");
  const [conflictResolution, setConflictResolution] = useState("");
  const [search, setSearch] = useState("");
  const [filter, setFilter] = useState("all");
  const [apiBase, setApiBase] = useState(() => localStorage.getItem("agent_api_url") || envApiUrl);
  const [apiKey, setApiKey] = useState(() => localStorage.getItem("agent_api_key") || "");
  const [settingsOpen, setSettingsOpen] = useState(false);
  const [createOpen, setCreateOpen] = useState(false);
  const [description, setDescription] = useState("");
  const [reply, setReply] = useState("");
  const [stakeholder, setStakeholder] = useState("");
  const [decisionComment, setDecisionComment] = useState("");
  const [decisionType, setDecisionType] = useState<"approved" | "rejected" | "request_changes">("approved");
  const [blockerOpen, setBlockerOpen] = useState(false);
  const [followUpOpen, setFollowUpOpen] = useState(false);
  const [blockerForm, setBlockerForm] = useState({ title: "", description: "", blocker_type: "technical", owner: "", due_at: "" });
  const [followUpForm, setFollowUpForm] = useState({ owner: "", message: "", due_at: "" });
  const [showDecision, setShowDecision] = useState(false);
  const [health, setHealth] = useState<"checking" | "online" | "offline">("checking");
  const [loading, setLoading] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  const config = useMemo<ApiConfig>(() => ({ baseUrl: apiBase, apiKey, accessToken }), [apiBase, apiKey, accessToken]);
  const publicConfig = useMemo<ApiConfig>(() => ({ baseUrl: apiBase, apiKey, accessToken: "" }), [apiBase, apiKey]);

  const loadIssues = useCallback(async () => {
    setLoading(true);
    try {
      const result = await request<IssueListResponse>("/api/v1/issues?limit=100&offset=0", config);
      setIssues(result.items || []);
      setTotalIssues(result.total || 0);
      setError("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to load issues.");
    } finally {
      setLoading(false);
    }
  }, [config]);

  const checkHealth = useCallback(async () => {
    try {
      await request("/health", { ...config, apiKey: "" });
      setHealth("online");
    } catch {
      setHealth("offline");
    }
  }, [config]);

  const loadIssue = useCallback(async (issueId: string) => {
    setSubmitting(true);
    try {
      const result = await request<IssueDetail>("/api/v1/issues/" + issueId, config);
      setDetail(result);
      setSelectedIssueId(issueId);
      setError("");
      return result;
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to load issue.");
      return null;
    } finally {
      setSubmitting(false);
    }
  }, [config]);

  const loadManagement = useCallback(async (issueId: string) => {
    try {
      const result = await request<any>("/api/v1/product/issues/" + issueId + "/management", config);
      setManagement(result);
    } catch {
      setManagement(null);
    }
  }, [config]);

  useEffect(() => {
    let cancelled = false;
    async function restoreSession() {
      setAuthReady(false);
      try {
        const status = await request<{ setup_required: boolean }>("/api/v1/auth/bootstrap-status", publicConfig);
        if (cancelled) return;
        setBootstrapNeeded(status.setup_required);
        if (accessToken) {
          const user = await request<AuthUser>("/api/v1/auth/me", config);
          if (!cancelled) setCurrentUser(user);
        } else {
          setCurrentUser(null);
        }
        if (!cancelled) setAuthError("");
      } catch (err) {
        if (!cancelled) {
          localStorage.removeItem("orbit_access_token");
          setAccessToken("");
          setCurrentUser(null);
          setAuthError(err instanceof Error ? err.message : "Unable to check workspace access.");
        }
      } finally {
        if (!cancelled) setAuthReady(true);
      }
    }
    void restoreSession();
    return () => { cancelled = true; };
  }, [apiBase, apiKey, accessToken]);

  useEffect(() => {
    if (currentUser) void loadIssues();
    else {
      setIssues([]);
      setTotalIssues(0);
      setDetail(null);
      setSelectedIssueId(null);
    }
    void checkHealth();
  }, [currentUser, loadIssues, checkHealth]);

  useEffect(() => {
    if (view === "product" && productIssueId) void loadManagement(productIssueId);
  }, [view, productIssueId, loadManagement]);

  const filteredIssues = useMemo(() => issues.filter((issue) => {
    const matchesSearch = issue.description.toLowerCase().includes(search.toLowerCase()) ||
      issue.issue_id.toLowerCase().includes(search.toLowerCase());
    const category = issue.classification?.category || "";
    const matchesFilter = filter === "all" ||
      (filter === "open" && !["done", "closed"].includes(issue.status)) ||
      (filter === "bug" && category === "bug") ||
      (filter === "feature" && ["new_feature", "enhancement"].includes(category));
    return matchesSearch && matchesFilter;
  }), [issues, search, filter]);

  const productIssues = issues.filter((issue) => ["new_feature", "enhancement"].includes(issue.classification?.category || ""));
  const selectedProductIssue = productIssues.find((issue) => issue.issue_id === productIssueId) || productIssues[0] || null;
  useEffect(() => {
    if (view === "product" && !productIssueId && productIssues.length) {
      setProductIssueId(productIssues[0].issue_id);
    }
  }, [view, productIssueId, issues]);

  async function submitAuthentication(event: FormEvent) {
    event.preventDefault();
    setAuthSubmitting(true);
    setAuthError("");
    try {
      const path = bootstrapNeeded ? "/api/v1/auth/bootstrap" : "/api/v1/auth/login";
      const payload = bootstrapNeeded ? authForm : { email: authForm.email, password: authForm.password };
      const result = await request<AuthResponse>(path, publicConfig, {
        method: "POST", body: JSON.stringify(payload)
      });
      localStorage.setItem("orbit_access_token", result.access_token);
      setAccessToken(result.access_token);
      setCurrentUser(result.user);
      setBootstrapNeeded(false);
      setAuthForm({ full_name: "", email: authForm.email, password: "" });
      setAuthError("");
    } catch (err) {
      setAuthError(err instanceof Error ? err.message : "Unable to authenticate.");
    } finally {
      setAuthSubmitting(false);
    }
  }

  function signOut() {
    localStorage.removeItem("orbit_access_token");
    setAccessToken("");
    setCurrentUser(null);
    setWorkspaceUsers([]);
    setView("overview");
    setNotice("");
    setError("");
  }

  const loadWorkspaceUsers = useCallback(async () => {
    if (currentUser?.role !== "admin") return;
    try {
      const result = await request<AuthUser[]>("/api/v1/auth/users", config);
      setWorkspaceUsers(result);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to load workspace users.");
    }
  }, [config, currentUser]);

  useEffect(() => {
    if (settingsOpen && currentUser?.role === "admin") void loadWorkspaceUsers();
  }, [settingsOpen, currentUser, loadWorkspaceUsers]);

  async function addWorkspaceUser(event: FormEvent) {
    event.preventDefault();
    setUserSubmitting(true);
    try {
      await request<AuthUser>("/api/v1/auth/users", config, { method: "POST", body: JSON.stringify(newUser) });
      setNewUser({ full_name: "", email: "", password: "", role: "requester" });
      await loadWorkspaceUsers();
      setNotice("Workspace user created with the selected role.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to create workspace user.");
    } finally {
      setUserSubmitting(false);
    }
  }

  async function updateWorkspaceUser(userId: string, changes: { role?: AuthUser["role"]; is_active?: boolean }) {
    setUserSubmitting(true);
    try {
      await request<AuthUser>("/api/v1/auth/users/" + userId, config, { method: "PATCH", body: JSON.stringify(changes) });
      await loadWorkspaceUsers();
      setNotice("Workspace access updated.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to update workspace access.");
    } finally {
      setUserSubmitting(false);
    }
  }

  async function createIssue(event: FormEvent) {
    event.preventDefault();
    if (description.trim().length < 10) return;
    setSubmitting(true);
    setError("");
    try {
      const result = await request<IssueDetail>("/api/v1/issues", config, {
        method: "POST", body: JSON.stringify({ description: description.trim() })
      });
      setDescription("");
      setCreateOpen(false);
      setDetail(result);
      setSelectedIssueId(result.issue_id);
      setView("issues");
      await loadIssues();
      setNotice("Issue submitted. The agent is gathering the details it needs.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to submit issue.");
    } finally {
      setSubmitting(false);
    }
  }

  async function sendReply(event: FormEvent) {
    event.preventDefault();
    if (!detail || !reply.trim()) return;
    setSubmitting(true);
    try {
      const result = await request<IssueDetail>("/api/v1/issues/" + detail.issue_id + "/messages", config, {
        method: "POST", body: JSON.stringify({ message: reply.trim() })
      });
      setDetail(result);
      setReply("");
      await loadIssues();
      if (result.is_complete) setNotice("Requirements are complete. The agent has moved the issue to the next workflow step.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to send your response.");
    } finally {
      setSubmitting(false);
    }
  }

  async function generatePlan() {
    if (!selectedProductIssue) return;
    setSubmitting(true);
    try {
      await request("/api/v1/product/issues/" + selectedProductIssue.issue_id + "/plans", config, {
        method: "POST", body: JSON.stringify({})
      });
      await loadManagement(selectedProductIssue.issue_id);
      setNotice("A draft PRD and engineering tickets have been generated.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to generate the product plan.");
    } finally {
      setSubmitting(false);
    }
  }

  async function submitDecision(event: FormEvent) {
    event.preventDefault();
    const plan = management?.plans?.[0];
    if (!plan || !stakeholder.trim() || decisionComment.trim().length < 3) return;
    setSubmitting(true);
    try {
      await request("/api/v1/product/plans/" + plan.prd_id + "/decisions", config, {
        method: "POST",
        body: JSON.stringify({ decision: decisionType, stakeholder: stakeholder.trim(), comment: decisionComment.trim() })
      });
      setShowDecision(false);
      setDecisionComment("");
      await loadManagement(plan.issue_id);
      setNotice("Stakeholder decision recorded.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to record the decision.");
    } finally {
      setSubmitting(false);
    }
  }

  async function updateTicket(ticketId: string, changes: Record<string, string | null>) {
    if (!selectedProductIssue) return;
    setSubmitting(true);
    try {
      await request("/api/v1/product/tickets/" + ticketId, config, {
        method: "PATCH", body: JSON.stringify(changes)
      });
      await loadManagement(selectedProductIssue.issue_id);
      setNotice("Ticket updated.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to update the ticket.");
    } finally {
      setSubmitting(false);
    }
  }

  async function createBlocker(event: FormEvent) {
    event.preventDefault();
    if (!selectedProductIssue) return;
    setSubmitting(true);
    try {
      await request("/api/v1/product/issues/" + selectedProductIssue.issue_id + "/blockers", config, {
        method: "POST",
        body: JSON.stringify({
          title: blockerForm.title.trim(),
          description: blockerForm.description.trim(),
          blocker_type: blockerForm.blocker_type,
          owner: blockerForm.owner.trim() || null,
          due_at: blockerForm.due_at ? new Date(blockerForm.due_at).toISOString() : null
        })
      });
      setBlockerForm({ title: "", description: "", blocker_type: "technical", owner: "", due_at: "" });
      setBlockerOpen(false);
      await loadManagement(selectedProductIssue.issue_id);
      setNotice("Blocker recorded.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to create blocker.");
    } finally {
      setSubmitting(false);
    }
  }

  async function resolveBlocker(blockerId: string) {
    if (!selectedProductIssue) return;
    setSubmitting(true);
    try {
      await request("/api/v1/product/blockers/" + blockerId, config, {
        method: "PATCH",
        body: JSON.stringify({ status: "resolved", resolution: "Resolved by a workspace stakeholder." })
      });
      await loadManagement(selectedProductIssue.issue_id);
      setNotice("Blocker marked as resolved.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to resolve blocker.");
    } finally {
      setSubmitting(false);
    }
  }

  async function createFollowUp(event: FormEvent) {
    event.preventDefault();
    if (!selectedProductIssue) return;
    setSubmitting(true);
    try {
      await request("/api/v1/product/issues/" + selectedProductIssue.issue_id + "/follow-ups", config, {
        method: "POST",
        body: JSON.stringify({
          owner: followUpForm.owner.trim(),
          message: followUpForm.message.trim(),
          due_at: followUpForm.due_at ? new Date(followUpForm.due_at).toISOString() : null
        })
      });
      setFollowUpForm({ owner: "", message: "", due_at: "" });
      setFollowUpOpen(false);
      await loadManagement(selectedProductIssue.issue_id);
      setNotice("Follow-up assigned.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to create follow-up.");
    } finally {
      setSubmitting(false);
    }
  }

  async function completeFollowUp(followUpId: string) {
    if (!selectedProductIssue) return;
    setSubmitting(true);
    try {
      await request("/api/v1/product/follow-ups/" + followUpId + "/complete", config, { method: "POST" });
      await loadManagement(selectedProductIssue.issue_id);
      setNotice("Follow-up marked as complete.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to complete follow-up.");
    } finally {
      setSubmitting(false);
    }
  }

  async function searchKnowledge(event: FormEvent) {
    event.preventDefault();
    if (!knowledgeQuery.trim()) return;
    setSubmitting(true);
    try {
      const result = await request<any>("/api/v1/knowledge/search?q=" + encodeURIComponent(knowledgeQuery.trim()), config);
      setKnowledgeResults(result.results || []);
      setError("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Knowledge search failed.");
    } finally {
      setSubmitting(false);
    }
  }

  async function addKnowledgeDocument(event: FormEvent) {
    event.preventDefault();
    if (knowledgeForm.title.trim().length < 3 || knowledgeForm.content.trim().length < 10) return;
    setSubmitting(true);
    try {
      const metadata = knowledgeForm.entity_key.trim()
        ? { entity_key: knowledgeForm.entity_key.trim() }
        : {};
      const created = await request<any>("/api/v1/knowledge/documents", config, {
        method: "POST",
        body: JSON.stringify({
          title: knowledgeForm.title.trim(),
          content: knowledgeForm.content.trim(),
          source_type: knowledgeForm.source_type,
          source_id: knowledgeForm.source_id.trim() || null,
          version: knowledgeForm.version.trim() || null,
          metadata
        })
      });
      setKnowledgeForm({ title: "", content: "", source_type: "product_document", source_id: "", version: "", entity_key: "" });
      setKnowledgeAddOpen(false);
      setKnowledgeResults((current) => [created, ...current]);
      setNotice("Knowledge document added.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to add the knowledge document.");
    } finally {
      setSubmitting(false);
    }
  }

  async function resolveConflict(conflictId: string) {
    if (!conflictResolvedBy.trim() || conflictResolution.trim().length < 10) return;
    if (!selectedProductIssue) return;
    setSubmitting(true);
    try {
      await request("/api/v1/product/conflicts/" + conflictId + "/resolve", config, {
        method: "POST",
        body: JSON.stringify({
          resolved_by: conflictResolvedBy.trim(),
          resolution: conflictResolution.trim()
        })
      });
      setConflictResolvedBy("");
      setConflictResolution("");
      await loadManagement(selectedProductIssue.issue_id);
      setNotice("Requirement conflict resolved.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to resolve the requirement conflict.");
    } finally {
      setSubmitting(false);
    }
  }

  async function closeProductIssue() {
    if (!selectedProductIssue) return;
    setSubmitting(true);
    try {
      await request("/api/v1/product/issues/" + selectedProductIssue.issue_id + "/close", config, {
        method: "POST"
      });
      await loadManagement(selectedProductIssue.issue_id);
      await loadIssues();
      setNotice("Issue closed after the delivery checks passed.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to close this issue.");
    } finally {
      setSubmitting(false);
    }
  }

  function openIssue(issueId: string) {
    setView("issues");
    void loadIssue(issueId);
  }

  function saveSettings(event: FormEvent) {
    event.preventDefault();
    const normalized = apiBase.trim().replace(/\/+$/, "");
    localStorage.setItem("agent_api_url", normalized);
    localStorage.setItem("agent_api_key", apiKey);
    setApiBase(normalized);
    setSettingsOpen(false);
    setNotice("Connection settings saved for this browser.");
  }

  const completed = issues.filter((issue) => issue.is_complete).length;
  const needsReview = issues.filter((issue) => issue.classification?.needs_human_review || issue.status.includes("review")).length;
  const openCount = issues.filter((issue) => !["done", "closed"].includes(issue.status)).length;
  const bugCount = issues.filter((issue) => issue.classification?.category === "bug").length;

  if (!authReady) {
    return <div className="auth-screen"><div className="auth-card"><div className="brand-mark"><Sparkles size={20} /></div><h1>Opening Orbit</h1><p>Checking workspace access…</p></div></div>;
  }

  if (!currentUser) {
    return (
      <div className="auth-screen">
        <form className="auth-card" onSubmit={submitAuthentication}>
          <div className="auth-brand"><div className="brand-mark"><Sparkles size={20} /></div><div><strong>orbit</strong><span>PRODUCT & ENGINEERING</span></div></div>
          <div className="eyebrow">{bootstrapNeeded ? "ONE-TIME WORKSPACE SETUP" : "SECURE WORKSPACE SIGN IN"}</div>
          <h1>{bootstrapNeeded ? "Create your workspace admin" : "Welcome back"}</h1>
          <p>{bootstrapNeeded ? "Create the first administrator. This setup screen closes after the first account is created." : "Sign in with the account created by your workspace administrator."}</p>
          {bootstrapNeeded && <label>Full name<input required minLength={2} value={authForm.full_name} onChange={(e) => setAuthForm({ ...authForm, full_name: e.target.value })} placeholder="Your name" /></label>}
          <label>Email address<input required type="email" value={authForm.email} onChange={(e) => setAuthForm({ ...authForm, email: e.target.value })} placeholder="you@company.com" /></label>
          <label>Password<input required type="password" minLength={bootstrapNeeded ? 12 : 1} value={authForm.password} onChange={(e) => setAuthForm({ ...authForm, password: e.target.value })} placeholder={bootstrapNeeded ? "At least 12 characters" : "Your password"} /></label>
          {authError && <div className="alert error-alert"><AlertCircle size={15} />{authError}</div>}
          <button className="primary-button auth-submit" disabled={authSubmitting}>{authSubmitting ? <LoaderCircle className="spin" size={16} /> : <LockKeyhole size={16} />}{bootstrapNeeded ? "Create admin account" : "Sign in"}</button>
          <span className="auth-footnote">Access is checked by the backend for every protected action.</span>
        </form>
      </div>
    );
  }

  const canProductManage = ["admin", "product_manager"].includes(currentUser.role);
  const canEngineer = ["admin", "engineer"].includes(currentUser.role);
  const canStakeholder = ["admin", "stakeholder"].includes(currentUser.role);
  const canManageUsers = currentUser.role === "admin";

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand"><div className="brand-mark"><Sparkles size={19} /></div><div><strong>orbit</strong><span>PRODUCT & ENGINEERING</span></div></div>
        <div className="workspace-switch"><div className="workspace-avatar">AC</div><div><strong>Acme workspace</strong><span>Development team</span></div><ChevronRight size={15} /></div>
        <div className="nav-label">WORKSPACE</div>
        <nav className="side-nav">
          <button className={view === "overview" ? "active" : ""} onClick={() => setView("overview")}><LayoutDashboard size={17} /> Overview</button>
          <button className={view === "issues" ? "active" : ""} onClick={() => { setView("issues"); setSelectedIssueId(null); setDetail(null); }}><CircleDot size={17} /> Issues <span className="nav-count">{totalIssues}</span></button>
          {currentUser.role !== "requester" && <button className={view === "product" ? "active" : ""} onClick={() => setView("product")}><GitPullRequestArrow size={17} /> Product planning</button>}
          <button className={view === "knowledge" ? "active" : ""} onClick={() => setView("knowledge")}><BookOpen size={17} /> Knowledge base</button>
        </nav>
        <div className="sidebar-bottom">
          <div className="help-card"><div className="help-icon"><Bot size={17} /></div><strong>Agent workspace</strong><p>AI-assisted intake, investigation and product planning.</p><span className="help-link">Human approval stays in control <ShieldCheck size={13} /></span></div>
          <button className="settings-nav" onClick={() => setSettingsOpen(true)}><Settings2 size={17} /> Settings</button>
          <div className="user-row"><div className="user-avatar">{currentUser.full_name.split(" ").map((part) => part[0]).join("").slice(0, 2).toUpperCase()}</div><div><strong>{currentUser.full_name}</strong><span>{titleCase(currentUser.role)}</span></div><button className="logout-icon" onClick={signOut} title="Sign out" aria-label="Sign out"><LogOut size={15} /></button><span className={"connection-dot " + health} /></div>
        </div>
      </aside>

      <main className="main-area">
        <header className="topbar">
          <div className="breadcrumbs"><span>Workspace</span><ChevronRight size={14} /><strong>{view === "overview" ? "Overview" : view === "issues" ? "Issues" : view === "product" ? "Product planning" : "Knowledge base"}</strong></div>
          <div className="topbar-actions">
            <span className={"api-status " + health}><span /> API {health === "online" ? "Connected" : health === "offline" ? "Offline" : "Checking"}</span>
            <button className="icon-button" aria-label="Settings" onClick={() => setSettingsOpen(true)}><Settings2 size={17} /></button>
            <span className="role-chip">{titleCase(currentUser.role)}</span>
            <button className="primary-button small" onClick={() => setCreateOpen(true)}><Plus size={16} /> New issue</button>
          </div>
        </header>

        <div className="page-content">
          {error && <div className="alert error-alert"><AlertCircle size={17} /><span>{error}</span><button onClick={() => setError("")}><X size={15} /></button></div>}
          {notice && <div className="alert notice-alert"><CheckCircle2 size={17} /><span>{notice}</span><button onClick={() => setNotice("")}><X size={15} /></button></div>}

          {view === "overview" && <section>
            <div className="page-heading"><div><div className="eyebrow"><span className="eyebrow-dot" /> YOUR ENGINEERING WORKSPACE</div><h1>Good afternoon.</h1><p>Here’s what’s happening across your product and engineering requests.</p></div><button className="primary-button" onClick={() => setCreateOpen(true)}><Plus size={17} /> Submit a request</button></div>
            <div className="metric-grid">
              <MetricCard label="Total issues" value={totalIssues} note="All recorded requests" icon={Layers3} tone="blue" />
              <MetricCard label="Open work" value={openCount} note="Needs attention" icon={Activity} tone="violet" />
              <MetricCard label="Requirements complete" value={completed} note={totalIssues ? Math.round(completed / totalIssues * 100) + "% of issues" : "No issues yet"} icon={CheckCircle2} tone="green" />
              <MetricCard label="Needs human review" value={needsReview} note="Approval or clarification" icon={ShieldCheck} tone="amber" />
            </div>
            <div className="dashboard-grid">
              <div className="panel recent-panel">
                <div className="panel-heading"><div><h2>Recent issues</h2><p>Latest updates from your workspace</p></div><button className="text-button" onClick={() => setView("issues")}>View all <ArrowUpRight size={15} /></button></div>
                {loading ? <div className="loading-state"><LoaderCircle className="spin" size={20} /> Loading issues…</div> : issues.length ? <div className="issue-list">{issues.slice(0, 6).map((issue) => <IssueRow key={issue.issue_id} issue={issue} onClick={() => openIssue(issue.issue_id)} />)}</div> : <EmptyState icon={FileText} title="No issues yet" text="Start by describing a bug, product idea or operational request." action={<button className="primary-button small" onClick={() => setCreateOpen(true)}><Plus size={15} /> Submit your first issue</button>} />}
              </div>
              <div className="panel snapshot-panel">
                <div className="panel-heading"><div><h2>Request mix</h2><p>By current classification</p></div><span className="snapshot-icon"><Gauge size={17} /></span></div>
                {[
                  ["Bugs", bugCount, "#e56b77"],
                  ["New features", issues.filter((i) => i.classification?.category === "new_feature").length, "#6889e8"],
                  ["Enhancements", issues.filter((i) => i.classification?.category === "enhancement").length, "#9276d8"],
                  ["Awaiting classification", issues.filter((i) => !i.classification).length, "#9aa5b5"]
                ].map(([label, count, color]) => <div className="mix-row" key={String(label)}><div className="mix-label"><span>{label}</span><strong>{count}</strong></div><div className="mix-track"><span style={{ width: (totalIssues ? Number(count) / totalIssues * 100 : 0) + "%", background: String(color) }} /></div></div>)}
                <div className="snapshot-foot"><span><span className="live-dot" /> Live from API</span><span>{totalIssues} records</span></div>
              </div>
            </div>
            <div className="workflow-banner"><div className="workflow-icon"><Zap size={19} /></div><div><strong>From request to verified outcome</strong><p>Orbit gathers context, classifies each request, investigates bugs or prepares product plans — with human approval at the right steps.</p></div><div className="workflow-steps"><span>Intake</span><ChevronRight size={13} /><span>Understand</span><ChevronRight size={13} /><span>Act</span><ChevronRight size={13} /><span>Review</span></div></div>
          </section>}

          {view === "issues" && <section>
            {detail ? <div>
              <button className="back-button" onClick={() => { setDetail(null); setSelectedIssueId(null); }}><ArrowLeft size={16} /> All issues</button>
              <div className="detail-heading"><div><div className="eyebrow">ISSUE #{shortId(detail.issue_id)}</div><h1>{detail.description}</h1><div className="detail-meta"><StatusPill value={detail.status} /><CategoryPill value={detail.classification?.category} /><span>Created {dateLabel(detail.created_at)}</span></div></div><button className="secondary-button" onClick={() => void loadIssue(detail.issue_id)}><Activity size={15} /> Refresh</button></div>
              <div className="detail-grid">
                <div className="panel conversation-panel">
                  <div className="panel-heading"><div><h2><MessageCircle size={17} /> Requirement conversation</h2><p>Clarify the request before the agent takes action.</p></div><span className="step-indicator">{detail.is_complete ? "Complete" : "Gathering context"}</span></div>
                  <div className="conversation-thread">{(detail.messages || []).map((message, index) => <div className={"message-row " + message.role} key={index}>
                    <div className="message-avatar">{message.role === "assistant" ? <Bot size={16} /> : "U"}</div>
                    <div className="message-content"><div className="message-author">{message.role === "assistant" ? "Orbit agent" : "You"} <span>{message.role === "assistant" ? "AI ASSISTANT" : "REQUESTER"}</span></div><div className="message-bubble">{message.content}</div></div>
                  </div>)}</div>
                  {detail.is_complete && <div className="complete-note"><CheckCircle2 size={17} /><div><strong>Initial requirement gathering complete</strong><span>You can still add a clarification or new evidence. The agent will re-evaluate the request.</span></div></div>}<form className="reply-box" onSubmit={sendReply}><textarea value={reply} onChange={(event) => setReply(event.target.value)} placeholder={detail.is_complete ? "Add a clarification, correction or new evidence…" : "Add more context for the agent…"} rows={3} /><div className="reply-footer"><span>{detail.is_complete ? "New information can change the issue classification." : "Answer the agent’s latest question to continue."}</span><button className="primary-button small" disabled={submitting || !reply.trim()}><Send size={14} /> {detail.is_complete ? "Send clarification" : "Send response"}</button></div></form>
                </div>
                <div className="side-stack">
                  <div className="panel info-panel"><div className="panel-heading compact"><h2>Agent assessment</h2><Sparkles size={16} /></div>
                    <div className="confidence-block"><div><span>Analysis confidence</span><strong>{Math.round((detail.analysis_confidence || 0) * 100)}%</strong></div><div className="confidence-track"><span style={{ width: Math.round((detail.analysis_confidence || 0) * 100) + "%" }} /></div></div>
                    <p className="assessment-text">{detail.analysis_summary || "The agent is collecting information to understand this request."}</p>
                    {detail.classification ? <div className="classification-card"><div className="classification-top"><CategoryPill value={detail.classification.category} /><strong>{Math.round((detail.classification.confidence || 0) * 100)}%</strong></div><p>{detail.classification.rationale}</p>{detail.classification.needs_human_review && <span className="review-hint"><ShieldCheck size={13} /> Human review required</span>}</div> : <div className="muted-callout">Classification happens after the required context has been gathered.</div>}
                  </div>
                  {detail.investigation_report && <div className="panel info-panel"><div className="panel-heading compact"><h2><Code2 size={16} /> Bug investigation</h2><StatusPill value={detail.investigation_report.status || "unknown"} /></div><h3 className="subheading">Root cause</h3><p className="assessment-text">{detail.investigation_report.root_cause}</p><h3 className="subheading">Evidence</h3><ul className="evidence-list">{(detail.investigation_report.evidence || []).map((item: string, index: number) => <li key={index}>{item}</li>)}</ul>{detail.investigation_report.test_result && <div className="test-result"><span className={detail.investigation_report.test_result.passed ? "test-pass" : "test-fail"}>{detail.investigation_report.test_result.passed ? <CheckCircle2 size={14} /> : <AlertCircle size={14} />} Sandbox tests {detail.investigation_report.test_result.passed ? "passed" : "failed"}</span><span>{detail.investigation_report.requires_human_review ? "Human review required" : "No review flag"}</span></div>}</div>}
                  <div className="panel info-panel"><div className="panel-heading compact"><h2>Activity timeline</h2><Clock3 size={16} /></div><div className="timeline">{(detail.timeline || []).slice().reverse().map((event, index) => <div className="timeline-event" key={index}><span className="timeline-marker" /><div><strong>{titleCase(event.event_type)}</strong><p>{event.message}</p><time>{dateLabel(event.timestamp)}</time></div></div>)}</div></div>
                  {currentUser.role !== "requester" && detail.classification && ["new_feature", "enhancement"].includes(detail.classification.category) && <button className="primary-button full-button" onClick={() => { setProductIssueId(detail.issue_id); setView("product"); }}><BriefcaseBusiness size={16} /> Open product planning <ArrowUpRight size={15} /></button>}
                </div>
              </div>
            </div> : <div>
              <div className="page-heading"><div><div className="eyebrow">REQUEST INTAKE & TRIAGE</div><h1>Issues</h1><p>Track requests from initial report through investigation and resolution.</p></div><button className="primary-button" onClick={() => setCreateOpen(true)}><Plus size={17} /> New issue</button></div>
              <div className="panel issue-table-panel">
                <div className="table-toolbar"><div className="search-input"><Search size={16} /><input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Search issues…" /></div><div className="filter-control"><Filter size={15} /><select value={filter} onChange={(event) => setFilter(event.target.value)}><option value="all">All issues</option><option value="open">Open work</option><option value="bug">Bugs</option><option value="feature">Product requests</option></select></div><span className="result-count">{filteredIssues.length} shown</span></div>
                {loading ? <div className="loading-state"><LoaderCircle className="spin" size={20} /> Loading issues…</div> : filteredIssues.length ? <div className="issue-list">{filteredIssues.map((issue) => <IssueRow key={issue.issue_id} issue={issue} onClick={() => openIssue(issue.issue_id)} />)}</div> : <EmptyState icon={Search} title="No matching issues" text="Try another search or create a new request." action={<button className="secondary-button" onClick={() => { setSearch(""); setFilter("all"); }}>Clear filters</button>} />}
              </div>
            </div>}
          </section>}

          {view === "product" && <section>
            <div className="page-heading"><div><div className="eyebrow">PRODUCT DELIVERY WORKSPACE</div><h1>Product planning</h1><p>Turn clarified feature requests into reviewable requirements and engineering work.</p></div></div>
            {!productIssues.length ? <EmptyState icon={BriefcaseBusiness} title="No product requests ready" text="Complete requirement gathering for a new feature or enhancement to see it here." action={<button className="secondary-button" onClick={() => setView("issues")}>Browse issues</button>} /> :
              <div className="product-layout">
                <div className="panel product-issue-picker"><div className="panel-heading"><div><h2>Product requests</h2><p>{productIssues.length} classified requests</p></div></div>{productIssues.map((issue) => <button key={issue.issue_id} className={"product-issue-option " + (selectedProductIssue?.issue_id === issue.issue_id ? "selected" : "")} onClick={() => { setProductIssueId(issue.issue_id); void loadIssue(issue.issue_id); }}><span className="product-issue-title">{issue.description}</span><span className="product-issue-meta"><CategoryPill value={issue.classification?.category} /><span>#{shortId(issue.issue_id)}</span></span></button>)}</div>
                <div className="product-main">
                  <div className="panel product-summary-card"><div className="panel-heading"><div><div className="eyebrow">SELECTED REQUEST</div><h2>{selectedProductIssue?.description}</h2><p>#{selectedProductIssue ? shortId(selectedProductIssue.issue_id) : ""} · {selectedProductIssue ? selectedProductIssue.status.replaceAll("_", " ") : ""}</p></div><button className="secondary-button small" onClick={() => selectedProductIssue && openIssue(selectedProductIssue.issue_id)}>Open issue <ArrowUpRight size={14} /></button></div>
                    {selectedProductIssue && canProductManage && <div className="plan-actions"><div><span className="helper-label">PRODUCT REQUIREMENT DOCUMENT</span><p>Generate a versioned PRD and linked engineering tickets from the clarified requirements.</p></div><button className="primary-button" disabled={submitting || !selectedProductIssue.is_complete} onClick={generatePlan}><Sparkles size={16} />{management?.plans?.length ? "Generate new version" : "Generate PRD & tickets"}</button></div>}
                  </div>
                  {management?.plans?.length ? <div className="panel prd-panel"><div className="panel-heading"><div><h2>Product requirements</h2><p>Latest version first · human approval required</p></div><StatusPill value={management.plans[0].status} /></div><div className="prd-content">
                    <div className="prd-title-row"><div><span className="version-tag">VERSION {management.plans[0].version}</span><h3>{management.plans[0].title}</h3></div><FileText size={22} /></div>
                    <p className="prd-problem">{management.plans[0].problem_statement}</p>{(management.plans[0].conflicts || []).map((conflict: any) => <div className="conflict-record" key={conflict.conflict_id}><div className="conflict-warning"><AlertCircle size={15} /><div><strong>{conflict.title}</strong><span>{conflict.description}</span></div><StatusPill value={conflict.status} /></div>{conflict.status === "open" && canStakeholder ? <form className="conflict-resolve-form" onSubmit={(event) => { event.preventDefault(); void resolveConflict(conflict.conflict_id); }}><label>Resolved by<input required minLength={2} value={conflictResolvedBy} onChange={(e) => setConflictResolvedBy(e.target.value)} placeholder="Stakeholder name" /></label><label>Resolution<textarea required minLength={10} rows={2} value={conflictResolution} onChange={(e) => setConflictResolution(e.target.value)} placeholder="Record the agreed rule and why it takes precedence…" /></label><button className="secondary-button small" disabled={submitting || !conflictResolvedBy.trim() || conflictResolution.trim().length < 10}>Resolve conflict</button></form> : <p className="conflict-resolution-note">Resolved by {conflict.resolved_by || "stakeholder"}: {conflict.resolution}</p>}</div>)}
                    <div className="prd-columns"><div><h4>Goals</h4><ul>{(management.plans[0].goals || []).map((x: string, i: number) => <li key={i}>{x}</li>)}</ul></div><div><h4>Acceptance criteria</h4><ul>{(management.plans[0].acceptance_criteria || []).map((x: string, i: number) => <li key={i}>{x}</li>)}</ul></div></div>
                    {canStakeholder && management.plans[0].status !== "approved" && <div className="approval-box"><div><strong><ShieldCheck size={16} /> Stakeholder approval</strong><p>The agent creates drafts only. A human stakeholder must make the decision.</p></div><button className="secondary-button small" onClick={() => setShowDecision((v) => !v)}>{showDecision ? "Cancel" : "Record decision"}</button></div>}
                    {showDecision && <form className="decision-form" onSubmit={submitDecision}><label>Stakeholder name<input required minLength={2} value={stakeholder} onChange={(e) => setStakeholder(e.target.value)} placeholder="Name of stakeholder" /></label><label>Decision<select value={decisionType} onChange={(e) => setDecisionType(e.target.value as "approved" | "rejected" | "request_changes")}><option value="approved">Approve PRD</option><option value="request_changes">Request changes</option><option value="rejected">Reject PRD</option></select></label><label>Decision comment<textarea required minLength={3} value={decisionComment} onChange={(e) => setDecisionComment(e.target.value)} placeholder="Add context for this decision…" rows={2} /></label><button className="primary-button small" disabled={submitting}><Check size={15} /> Record decision</button></form>}
                  </div></div> : <div className="panel panel-placeholder"><EmptyState icon={FileText} title="No PRD generated yet" text="Generate a product plan to create a first-draft PRD and engineering ticket breakdown." /></div>}
                  {management?.tickets?.length > 0 && <div className="panel tickets-panel"><div className="panel-heading"><div><h2>Engineering tickets</h2><p>Work items generated from the PRD</p></div><span className="ticket-count">{management.tickets.length} tickets</span></div><div className="ticket-list">{management.tickets.map((ticket: any) => <div className="ticket-row" key={ticket.ticket_id}><div className="ticket-type-icon"><Code2 size={16} /></div><div className="ticket-main"><strong>{ticket.title}</strong><span>{titleCase(ticket.ticket_type)} · {titleCase(ticket.priority)} priority</span></div>{canEngineer && <input className="ticket-owner-input" aria-label="Ticket owner" defaultValue={ticket.owner || ""} placeholder="Assign owner" onBlur={(e) => { const value = e.currentTarget.value.trim(); if (value !== (ticket.owner || "")) void updateTicket(ticket.ticket_id, { owner: value || null }); }} disabled={submitting} />}
                      {canEngineer && <select aria-label="Ticket priority" value={ticket.priority} onChange={(e) => void updateTicket(ticket.ticket_id, { priority: e.target.value })} disabled={submitting}><option value="critical">Critical</option><option value="high">High</option><option value="medium">Medium</option><option value="low">Low</option></select>}
                      {canEngineer && <select aria-label="Ticket status" value={ticket.status} onChange={(e) => void updateTicket(ticket.ticket_id, { status: e.target.value })} disabled={submitting}><option value="open">Open</option><option value="in_progress">In progress</option><option value="blocked">Blocked</option><option value="done">Done</option></select>}</div>)}</div></div>}
                  {management && <div className="panel blockers-panel"><div className="panel-heading"><div><h2>Blockers & follow-ups</h2><p>Track delivery dependencies and named actions.</p></div><div className="panel-actions">{(canEngineer || canProductManage) && <button className="secondary-button small" onClick={() => { setBlockerOpen((v) => !v); setFollowUpOpen(false); }}><Plus size={14} /> Add blocker</button>}{(canProductManage || canStakeholder) && <button className="secondary-button small" onClick={() => { setFollowUpOpen((v) => !v); setBlockerOpen(false); }}><Plus size={14} /> Add follow-up</button>}</div></div><div className="blocker-followup-grid"><div><h3>Blockers</h3>{management.blockers?.length ? management.blockers.map((item: any) => <div className="work-item" key={item.blocker_id}><div><strong>{item.title}</strong><span>{titleCase(item.blocker_type)} · {item.owner || "No owner"}{item.due_at ? " · Due " + dateLabel(item.due_at) : ""}</span></div><div className="work-item-actions"><StatusPill value={item.status}/>{item.status === "open" && <button className="text-button" disabled={submitting} onClick={() => void resolveBlocker(item.blocker_id)}>Resolve</button>}</div></div>) : <p className="empty-inline">No blockers recorded.</p>}{blockerOpen && (canEngineer || canProductManage) && <form className="inline-work-form" onSubmit={createBlocker}><label>Title<input required minLength={5} value={blockerForm.title} onChange={(e) => setBlockerForm({ ...blockerForm, title: e.target.value })}/></label><label>Description<textarea required minLength={10} rows={2} value={blockerForm.description} onChange={(e) => setBlockerForm({ ...blockerForm, description: e.target.value })}/></label><div className="form-two-col"><label>Type<select value={blockerForm.blocker_type} onChange={(e) => setBlockerForm({ ...blockerForm, blocker_type: e.target.value })}><option value="technical">Technical</option><option value="dependency">Dependency</option><option value="resource">Resource</option><option value="decision">Decision</option><option value="external">External</option></select></label><label>Owner<input value={blockerForm.owner} onChange={(e) => setBlockerForm({ ...blockerForm, owner: e.target.value })} placeholder="Optional"/></label></div><label>Due date<input type="date" value={blockerForm.due_at} onChange={(e) => setBlockerForm({ ...blockerForm, due_at: e.target.value })}/></label><button className="primary-button small" disabled={submitting}>Save blocker</button></form>}</div><div><h3>Follow-ups</h3>{management.follow_ups?.length ? management.follow_ups.map((item: any) => <div className="work-item" key={item.follow_up_id}><div><strong>{item.message}</strong><span>{item.owner}{item.due_at ? " · Due " + dateLabel(item.due_at) : ""}</span></div><div className="work-item-actions"><StatusPill value={item.status}/>{item.status === "pending" && (canEngineer || canProductManage || canStakeholder) && <button className="text-button" disabled={submitting} onClick={() => void completeFollowUp(item.follow_up_id)}>Complete</button>}</div></div>) : <p className="empty-inline">No follow-ups assigned.</p>}{followUpOpen && (canProductManage || canStakeholder) && <form className="inline-work-form" onSubmit={createFollowUp}><label>Owner<input required minLength={2} value={followUpForm.owner} onChange={(e) => setFollowUpForm({ ...followUpForm, owner: e.target.value })} placeholder="Person responsible"/></label><label>Action<textarea required minLength={5} rows={2} value={followUpForm.message} onChange={(e) => setFollowUpForm({ ...followUpForm, message: e.target.value })} placeholder="Describe the follow-up action"/></label><label>Due date<input type="date" value={followUpForm.due_at} onChange={(e) => setFollowUpForm({ ...followUpForm, due_at: e.target.value })}/></label><button className="primary-button small" disabled={submitting}>Assign follow-up</button></form>}</div></div></div>}
                  {management?.closure_validation && <div className="closure-note"><ShieldCheck size={17} /><span>Closure readiness: <strong>{management.closure_validation.eligible ? "Ready" : "Outstanding work remains"}</strong></span>{management.closure_validation.eligible && canStakeholder && <button className="primary-button small" disabled={submitting || selectedProductIssue?.status === "closed"} onClick={closeProductIssue}>{selectedProductIssue?.status === "closed" ? "Issue closed" : "Close issue"}</button>}{!management.closure_validation.eligible && <ul>{(management.closure_validation.missing_requirements || []).map((item: string, index: number) => <li key={index}>{item}</li>)}</ul>}</div>}
                </div>
              </div>}
          </section>}

          {view === "knowledge" && <section>
            <div className="page-heading"><div><div className="eyebrow">ORGANISATIONAL CONTEXT</div><h1>Knowledge base</h1><p>Search the documents and historical context used by the agent during issue triage.</p></div>{canProductManage && <button className="primary-button" onClick={() => setKnowledgeAddOpen((value) => !value)}><Plus size={16} /> Add document</button>}</div>
            <div className="panel knowledge-panel"><form className="knowledge-search" onSubmit={searchKnowledge}><div className="search-input"><Search size={17} /><input value={knowledgeQuery} onChange={(e) => setKnowledgeQuery(e.target.value)} placeholder="Search product docs, business rules, historical issues…" /></div><button className="primary-button" disabled={submitting || !knowledgeQuery.trim()}><Search size={16} /> Search knowledge</button></form>
              {knowledgeAddOpen && canProductManage && <form className="knowledge-add-form" onSubmit={addKnowledgeDocument}><div className="knowledge-form-heading"><div><strong>Add organisational knowledge</strong><span>New content is indexed and available to future issue workflows.</span></div><button type="button" className="icon-button" onClick={() => setKnowledgeAddOpen(false)} aria-label="Close form"><X size={16}/></button></div><label>Document title<input required minLength={3} maxLength={500} value={knowledgeForm.title} onChange={(e) => setKnowledgeForm({ ...knowledgeForm, title: e.target.value })} placeholder="e.g. Report export retention policy"/></label><label>Content<textarea required minLength={10} maxLength={20000} rows={4} value={knowledgeForm.content} onChange={(e) => setKnowledgeForm({ ...knowledgeForm, content: e.target.value })} placeholder="Add the policy, product documentation or historical issue details…"/></label><div className="form-two-col"><label>Source type<select value={knowledgeForm.source_type} onChange={(e) => setKnowledgeForm({ ...knowledgeForm, source_type: e.target.value })}><option value="product_document">Product document</option><option value="historical_issue">Historical issue</option><option value="prd">PRD</option><option value="business_rule">Business rule</option></select></label><label>Source ID <span className="optional-label">Optional</span><input value={knowledgeForm.source_id} onChange={(e) => setKnowledgeForm({ ...knowledgeForm, source_id: e.target.value })} placeholder="Document or policy ID"/></label><label>Version <span className="optional-label">Optional</span><input value={knowledgeForm.version} onChange={(e) => setKnowledgeForm({ ...knowledgeForm, version: e.target.value })} placeholder="e.g. 1.0"/></label><label>Entity key <span className="optional-label">Optional</span><input value={knowledgeForm.entity_key} onChange={(e) => setKnowledgeForm({ ...knowledgeForm, entity_key: e.target.value })} placeholder="Shared key for related rules"/></label></div><div className="knowledge-form-footer"><span>Entity keys help the prototype flag potentially conflicting sources.</span><button className="primary-button small" disabled={submitting || knowledgeForm.title.trim().length < 3 || knowledgeForm.content.trim().length < 10}>{submitting ? <LoaderCircle className="spin" size={14}/> : <Plus size={14}/>} Save document</button></div></form>}
              {knowledgeResults.length ? <div className="knowledge-results">{knowledgeResults.map((item: any, index: number) => <div className="knowledge-result" key={item.knowledge_id || index}><div className="knowledge-result-top"><span className="source-type">{titleCase(item.source_type || "source")}</span><span className="match-score">{typeof item.similarity === "number" ? Math.round(item.similarity * 100) + "% match" : ""}</span></div><h3>{item.title}</h3><p>{item.content}</p><div className="knowledge-result-foot"><span className="result-source">Source ID: {item.source_id || item.knowledge_id || "Not provided"}</span>{item.possible_conflict && <span className="conflict-result-tag"><AlertCircle size={12}/> Possible conflict</span>}{item.is_stale && <span className="stale-result-tag">Stale source</span>}</div></div>)}</div> : <EmptyState icon={BookOpen} title="Search organisational knowledge" text="Enter a topic or phrase to retrieve relevant active documents and historical issue context." />}
            </div>
          </section>}
        </div>
      </main>

      {createOpen && <div className="modal-backdrop" onMouseDown={(e) => { if (e.target === e.currentTarget) setCreateOpen(false); }}><div className="modal"><div className="modal-heading"><div><div className="eyebrow">NEW REQUEST</div><h2>What do you need help with?</h2><p>Describe a bug, feature idea or operational request. The agent will ask follow-up questions.</p></div><button className="icon-button" onClick={() => setCreateOpen(false)}><X size={18} /></button></div><form onSubmit={createIssue}><label className="field-label" htmlFor="issue-description">Request description</label><textarea id="issue-description" autoFocus rows={5} minLength={10} maxLength={5000} required value={description} onChange={(e) => setDescription(e.target.value)} placeholder="Example: The monthly revenue export is missing transactions from the previous day…" /><div className="modal-foot"><span>{description.length}/5000 characters · Minimum 10</span><button className="primary-button" disabled={submitting || description.trim().length < 10}>{submitting ? <LoaderCircle className="spin" size={16} /> : <Sparkles size={16} />} Start with AI</button></div></form></div></div>}

      {settingsOpen && <div className="modal-backdrop" onMouseDown={(e) => { if (e.target === e.currentTarget) setSettingsOpen(false); }}><div className="modal settings-modal"><div className="modal-heading"><div><div className="eyebrow">CONFIGURATION</div><h2>API connection</h2><p>Connect this interface to your local or deployed FastAPI service.</p></div><button className="icon-button" onClick={() => setSettingsOpen(false)}><X size={18} /></button></div><form onSubmit={saveSettings}><label className="field-label">API base URL<input required value={apiBase} onChange={(e) => setApiBase(e.target.value)} placeholder="http://localhost:8000" /></label><label className="field-label">API access key <span className="optional-label">Optional</span><input type="password" value={apiKey} onChange={(e) => setApiKey(e.target.value)} placeholder="Only needed when APP_API_ACCESS_TOKEN is configured" /></label><div className="security-note"><ShieldCheck size={16} /><span>The key is stored in this browser’s local storage and sent only to the configured API origin. Do not use a shared computer.</span></div><div className="modal-foot"><span>API health is checked automatically.</span><button className="primary-button">Save connection</button></div></form>
        <div className="identity-summary"><div><strong>Signed in as {currentUser.full_name}</strong><span>{currentUser.email} · {titleCase(currentUser.role)}</span></div><button type="button" className="secondary-button small" onClick={signOut}><LogOut size={14} /> Sign out</button></div>
        
        {canManageUsers && <section className="user-admin-section">
          <div className="admin-section-heading"><div><h3><Users size={16} /> Workspace members</h3><p>Create accounts, assign roles and suspend access.</p></div><button type="button" className="secondary-button small" onClick={() => void loadWorkspaceUsers()}>Refresh</button></div>
          <form className="admin-user-form" onSubmit={addWorkspaceUser}>
            <label>Full name<input required minLength={2} value={newUser.full_name} onChange={(e) => setNewUser({ ...newUser, full_name: e.target.value })} /></label>
            <label>Email<input required type="email" value={newUser.email} onChange={(e) => setNewUser({ ...newUser, email: e.target.value })} /></label>
            <label>Initial password<input required type="password" minLength={12} value={newUser.password} onChange={(e) => setNewUser({ ...newUser, password: e.target.value })} placeholder="At least 12 characters" /></label>
            <label>Role<select value={newUser.role} onChange={(e) => setNewUser({ ...newUser, role: e.target.value as AuthUser["role"] })}><option value="requester">Requester</option><option value="engineer">Engineer</option><option value="product_manager">Product manager</option><option value="stakeholder">Stakeholder</option><option value="admin">Admin</option></select></label>
            <button className="primary-button small" disabled={userSubmitting}>{userSubmitting ? "Creating…" : "Add user"}</button>
          </form>
          <div className="admin-user-list">{workspaceUsers.map((member) => <div className="admin-user-row" key={member.user_id}>
            <div><strong>{member.full_name}</strong><span>{member.email} · {member.is_active ? "Active" : "Suspended"}</span></div>
            <select value={member.role} disabled={userSubmitting || member.user_id === currentUser.user_id} onChange={(e) => void updateWorkspaceUser(member.user_id, { role: e.target.value as AuthUser["role"] })}><option value="requester">Requester</option><option value="engineer">Engineer</option><option value="product_manager">Product manager</option><option value="stakeholder">Stakeholder</option><option value="admin">Admin</option></select>
            <button type="button" className="text-button" disabled={userSubmitting || member.user_id === currentUser.user_id} onClick={() => void updateWorkspaceUser(member.user_id, { is_active: !member.is_active })}>{member.is_active ? "Suspend" : "Restore"}</button>
          </div>)}</div>
          <div className="role-reference">
            <strong>Role permissions</strong>
            <span><b>Requester</b> — submit and track own requests.</span>
            <span><b>Engineer</b> — read issues and update engineering tickets.</span>
            <span><b>Product manager</b> — create PRDs, manage blockers and organisational knowledge.</span>
            <span><b>Stakeholder</b> — approve PRDs, resolve conflicts and close completed work.</span>
            <span><b>Admin</b> — all permissions and user administration.</span>
          </div>
        </section>}
      </div></div>}
    </div>
  );
}

export default App;

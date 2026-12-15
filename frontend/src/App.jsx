import React from "react";
import { useCallback, useEffect, useMemo, useState } from "react";
import {
  Activity, AlertCircle, ArrowUpRight, Bot, Boxes, Braces, Check,
  ChevronDown, CircleHelp, Code2, Command, FileCode2, GitBranch,
  Github, LayoutDashboard, LoaderCircle, MessageSquare, Network,
  Plus, RefreshCw, Search, Send, Settings2, Sparkles, Terminal,
  Workflow, X, Zap
} from "lucide-react";
import { api } from "./api.js";
import GraphView from "./components/GraphView.jsx";

const NAV_ITEMS = [
  { id: "overview", label: "Overview", icon: LayoutDashboard, group: "WORKSPACE" },
  { id: "repositories", label: "Repositories", icon: Github, group: "WORKSPACE" },
  { id: "chat", label: "AI Code Chat", icon: MessageSquare, group: "INTELLIGENCE" },
  { id: "analysis", label: "Code Intelligence", icon: Network, group: "INTELLIGENCE" },
  { id: "impact", label: "Impact Explorer", icon: Workflow, group: "INTELLIGENCE" },
  { id: "trace", label: "Execution Trace", icon: GitBranch, group: "INTELLIGENCE" },
];

function getRepoName(repo) {
  return repo?.name || repo?.github_url?.split("/").filter(Boolean).pop() || `Repository ${repo?.id}`;
}

function getErrorMessage(error) {
  return error instanceof Error ? error.message : "Something went wrong.";
}

function StatCard({ label, value, icon: Icon, hint }) {
  return (
    <div className="stat-card">
      <div className="stat-top"><span>{label}</span><span className="stat-icon"><Icon size={17} /></span></div>
      <div className="stat-value">{value ?? "—"}</div>
      <div className="stat-hint">{hint}</div>
    </div>
  );
}

function EmptyState({ icon: Icon = Boxes, title, description, action }) {
  return (
    <div className="empty-state">
      <div className="empty-icon"><Icon size={23} /></div>
      <h3>{title}</h3>
      <p>{description}</p>
      {action}
    </div>
  );
}

function StatusPill({ status }) {
  const normalized = String(status || "unknown").toLowerCase();
  return <span className={`status-pill ${normalized}`}>{normalized}</span>;
}

function App() {
  const [page, setPage] = useState("overview");
  const [repositories, setRepositories] = useState([]);
  const [selectedId, setSelectedId] = useState("");
  const [loadingRepos, setLoadingRepos] = useState(true);
  const [busy, setBusy] = useState("");
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [showCreate, setShowCreate] = useState(false);
  const [analysis, setAnalysis] = useState(null);
  const [analysisLoading, setAnalysisLoading] = useState(false);
  const [chatSessions, setChatSessions] = useState({});

  const chatMessages = chatSessions[selectedId] || [];
  const updateChatMessages = (updater) => {
    if (!selectedId) return;
    setChatSessions((current) => ({
      ...current,
      [selectedId]: typeof updater === "function"
        ? updater(current[selectedId] || [])
        : updater,
    }));
  };

  const selectedRepo = useMemo(
    () => repositories.find((repo) => String(repo.id) === String(selectedId)),
    [repositories, selectedId]
  );

  const loadRepositories = useCallback(async (preserveSelection = true) => {
    setLoadingRepos(true);
    setError("");
    try {
      const data = await api.listRepositories();
      const list = Array.isArray(data) ? data : [];
      setRepositories(list);
      setSelectedId((current) => {
        if (preserveSelection && list.some((repo) => String(repo.id) === String(current))) return current;
        return list.length ? String(list[0].id) : "";
      });
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoadingRepos(false);
    }
  }, []);

  useEffect(() => { loadRepositories(false); }, [loadRepositories]);

  const refreshAnalysis = useCallback(async () => {
    if (!selectedId) return;
    setAnalysisLoading(true);
    setError("");
    try {
      const result = await api.getAnalysis(selectedId);
      setAnalysis(result);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setAnalysisLoading(false);
    }
  }, [selectedId]);

  useEffect(() => {
    setAnalysis(null);
    if (selectedId && page === "analysis") refreshAnalysis();
  }, [selectedId, page, refreshAnalysis]);

  async function handleCreate(payload) {
    setBusy("create");
    setError("");
    try {
      const created = await api.createRepository(payload);
      await loadRepositories(false);
      setSelectedId(String(created.id));
      setShowCreate(false);
      setNotice("Repository added successfully.");
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setBusy("");
    }
  }

  async function handleIngest() {
    if (!selectedId || selectedRepo?.ingestion_status === "processing") return;
    setBusy("ingest");
    setError("");
    setNotice("");
    try {
      const result = await api.ingestRepository(selectedId);
      setNotice(`Indexing completed. ${result?.stored_chunks ?? "Your"} code chunks stored.`);
      await loadRepositories(true);
      if (page === "analysis") await refreshAnalysis();
    } catch (err) {
      setError(getErrorMessage(err));
      await loadRepositories(true);
    } finally {
      setBusy("");
    }
  }

  const pageTitle = NAV_ITEMS.find((item) => item.id === page)?.label || "Overview";

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-mark"><Command size={20} /></div>
          <div><div className="brand-name">codemind<span>.</span></div><div className="brand-caption">CODEBASE INTELLIGENCE</div></div>
        </div>

        <div className="workspace-switcher">
          <div className="workspace-avatar">C</div>
          <div className="workspace-copy"><strong>Personal workspace</strong><span>Developer plan</span></div>
          <ChevronDown size={15} className="muted" />
        </div>

        {["WORKSPACE", "INTELLIGENCE"].map((group) => (
          <div className="nav-group" key={group}>
            <div className="nav-label">{group}</div>
            {NAV_ITEMS.filter((item) => item.group === group).map(({ id, label, icon: Icon }) => (
              <button key={id} className={`nav-item ${page === id ? "active" : ""}`} onClick={() => setPage(id)}>
                <Icon size={17} /><span>{label}</span>
                {id === "chat" && <span className="nav-new">AI</span>}
              </button>
            ))}
          </div>
        ))}

        <div className="sidebar-bottom">
          <div className="api-status"><span className="pulse-dot" /><span>API connection</span><span className="api-status-label">LIVE CHECK</span></div>
          <button className="nav-item settings-item" onClick={() => setPage("settings")}><Settings2 size={17} /><span>Settings</span></button>
          <div className="profile-row"><div className="profile-avatar">CM</div><div><strong>CodeMind User</strong><span>Local environment</span></div><ChevronDown size={15} /></div>
        </div>
      </aside>

      <main className="main-area">
        <header className="topbar">
          <div className="breadcrumbs"><span>Workspace</span><span className="crumb-sep">/</span><strong>{pageTitle}</strong></div>
          <div className="topbar-actions">
            <label className="active-repo-control">
              <span>ACTIVE REPOSITORY</span>
              <select
                aria-label="Select active repository"
                value={selectedId}
                onChange={(event) => setSelectedId(event.target.value)}
                disabled={loadingRepos || repositories.length === 0}
              >
                {repositories.length === 0
                  ? <option value="">No repositories</option>
                  : repositories.map((repo) => (
                    <option key={repo.id} value={String(repo.id)}>{getRepoName(repo)}</option>
                  ))}
              </select>
            </label>
            <div className="connection-chip"><span className="pulse-dot" /> API configured</div>
            <button className="icon-button" title="Refresh repositories" aria-label="Refresh repositories" onClick={() => loadRepositories(true)} disabled={loadingRepos}>
              <RefreshCw className={loadingRepos ? "spin" : ""} size={16} />
            </button>
            <div className="top-avatar">CM</div>
          </div>
        </header>

        <div className="page-content">
          {error && <div className="alert alert-error"><AlertCircle size={17} /><span>{error}</span><button onClick={() => setError("")}><X size={15} /></button></div>}
          {notice && <div className="alert alert-success"><Check size={17} /><span>{notice}</span><button onClick={() => setNotice("")}><X size={15} /></button></div>}

          {page === "overview" && (
            <OverviewPage
              repositories={repositories}
              selectedRepo={selectedRepo}
              loading={loadingRepos}
              onNavigate={setPage}
              onCreate={() => setShowCreate(true)}
              onIngest={handleIngest}
              busy={busy}
              analysis={analysis}
            />
          )}
          {page === "repositories" && (
            <RepositoriesPage
              repositories={repositories}
              selectedId={selectedId}
              onSelect={setSelectedId}
              onCreate={() => setShowCreate(true)}
              onIngest={handleIngest}
              busy={busy}
              loading={loadingRepos}
            />
          )}
          {page === "chat" && (
            <ChatPage
              repo={selectedRepo}
              messages={chatMessages}
              setMessages={updateChatMessages}
              onNavigate={setPage}
            />
          )}
          {page === "analysis" && (
            <AnalysisPage
              repo={selectedRepo}
              analysis={analysis}
              loading={analysisLoading}
              onRefresh={refreshAnalysis}
              onNavigate={setPage}
            />
          )}
          {page === "impact" && <ImpactPage repo={selectedRepo} />}
          {page === "trace" && <TracePage repo={selectedRepo} />}
          {page === "settings" && <SettingsPage />}
        </div>
      </main>

      {showCreate && <CreateRepositoryModal onClose={() => setShowCreate(false)} onSubmit={handleCreate} busy={busy === "create"} />}
    </div>
  );
}

function PageHeading({ eyebrow, title, description, action }) {
  return (
    <div className="page-heading">
      <div><div className="eyebrow">{eyebrow}</div><h1>{title}</h1><p>{description}</p></div>
      {action && <div className="heading-action">{action}</div>}
    </div>
  );
}

function OverviewPage({ repositories, selectedRepo, loading, onNavigate, onCreate, onIngest, busy }) {
  const indexed = repositories.filter((repo) => repo.ingestion_status === "completed").length;
  const totalChunks = repositories.reduce((sum, repo) => sum + (repo.total_chunks || 0), 0);
  return (
    <>
      <PageHeading eyebrow="YOUR WORKSPACE" title="Good to see you." description="Understand your codebase. Trace every connection. Build with context."
        action={<button className="button button-primary" onClick={onCreate}><Plus size={16} /> Add repository</button>} />
      <div className="hero-card">
        <div className="hero-grid" />
        <div className="hero-content">
          <div className="hero-tag"><Sparkles size={13} /> CODE INTELLIGENCE, UNLOCKED</div>
          <h2>Your codebase has a story.<br /><span>Let's understand it.</span></h2>
          <p>Ask questions, explore dependencies, and follow execution paths across your code.</p>
          <button className="button button-light" onClick={() => onNavigate(selectedRepo?.ingestion_status === "completed" ? "chat" : "repositories")}>{selectedRepo?.ingestion_status === "completed" ? "Ask your codebase" : "Set up a repository"} <ArrowUpRight size={16} /></button>
        </div>
        <div className="hero-orbit"><div className="orbit-ring ring-one" /><div className="orbit-ring ring-two" /><div className="orbit-core"><Braces size={34} /></div><div className="orbit-node node-one"><Code2 size={15} /></div><div className="orbit-node node-two"><GitBranch size={15} /></div><div className="orbit-node node-three"><Bot size={15} /></div></div>
      </div>

      <div className="section-title-row"><div><h2>Workspace overview</h2><p>A quick look at your indexed code.</p></div><span className="live-label"><span className="pulse-dot" /> LIVE DATA</span></div>
      <div className="stats-grid">
        <StatCard label="Repositories" value={loading ? "…" : repositories.length} icon={Github} hint="Connected to workspace" />
        <StatCard label="Indexed repositories" value={loading ? "…" : indexed} icon={Check} hint="Successfully indexed" />
        <StatCard label="Code chunks" value={loading ? "…" : totalChunks.toLocaleString()} icon={Boxes} hint="Available for retrieval" />
        <StatCard label="AI search" value={selectedRepo?.ingestion_status === "completed" ? "Ready" : "Not ready"} icon={Zap} hint={selectedRepo?.ingestion_status === "completed" ? "Selected repository is indexed" : "Index a repository to ask questions"} />
      </div>

      <div className="section-title-row"><div><h2>Recent repositories</h2><p>Your connected codebases.</p></div><button className="text-button" onClick={() => onNavigate("repositories")}>View all <ArrowUpRight size={14} /></button></div>
      {loading ? <LoadingState label="Loading repositories…" /> : repositories.length === 0 ? (
        <EmptyState icon={Github} title="No repositories yet" description="Connect a GitHub repository to start exploring your codebase."
          action={<button className="button button-primary" onClick={onCreate}><Plus size={15} /> Connect repository</button>} />
      ) : (
        <div className="repo-grid">
          {repositories.slice(0, 4).map((repo) => <RepositoryCard key={repo.id} repo={repo} onOpen={() => onNavigate("repositories")} />)}
        </div>
      )}
      {selectedRepo && <div className="quick-action-card"><div className="quick-icon"><Sparkles size={18} /></div><div className="quick-copy"><strong>Ready to inspect {getRepoName(selectedRepo)}?</strong><span>Index the latest source code before asking questions.</span></div><button className="button button-secondary" disabled={busy === "ingest"} onClick={onIngest}>{busy === "ingest" ? <LoaderCircle className="spin" size={15} /> : <Zap size={15} />} {busy === "ingest" ? "Indexing…" : "Run indexing"}</button></div>}
    </>
  );
}

function RepositoryCard({ repo, onOpen }) {
  return (
    <button className="repo-card" onClick={onOpen}>
      <div className="repo-card-top"><div className="repo-icon"><Github size={19} /></div><StatusPill status={repo.ingestion_status} /></div>
      <h3>{getRepoName(repo)}</h3>
      <p className="repo-url">{repo.github_url}</p>
      <div className="repo-card-footer"><span><FileCode2 size={14} /> {repo.scanned_files ?? 0} files</span><span><Boxes size={14} /> {repo.total_chunks ?? 0} chunks</span></div>
    </button>
  );
}

function RepositoriesPage({ repositories, selectedId, onSelect, onCreate, onIngest, busy, loading }) {
  const [search, setSearch] = useState("");
  const filteredRepositories = repositories.filter((repo) => {
    const query = search.trim().toLowerCase();
    return !query || getRepoName(repo).toLowerCase().includes(query) || String(repo.github_url || "").toLowerCase().includes(query);
  });
  return (
    <>
      <PageHeading eyebrow="WORKSPACE" title="Repositories" description="Connect, index, and manage the codebases you want CodeMind to understand."
        action={<button className="button button-primary" onClick={onCreate}><Plus size={16} /> Connect repository</button>} />
      {loading ? <LoadingState label="Loading repositories…" /> : repositories.length === 0 ? (
        <EmptyState icon={Github} title="Your workspace is empty" description="Add a public GitHub repository to begin." action={<button className="button button-primary" onClick={onCreate}><Plus size={15} /> Add repository</button>} />
      ) : (
        <div className="repository-layout">
          <div className="repo-list-panel">
            <div className="panel-heading"><strong>Connected repositories</strong><span>{filteredRepositories.length} of {repositories.length}</span></div>
            <div className="repo-search-wrap">
              <Search size={14} />
              <input
                aria-label="Search repositories"
                value={search}
                onChange={(event) => setSearch(event.target.value)}
                placeholder="Find a repository…"
              />
              {search && <button type="button" aria-label="Clear search" onClick={() => setSearch("")}><X size={13} /></button>}
            </div>
            {filteredRepositories.length === 0
              ? <div className="repo-filter-empty">No repositories match “{search}”.</div>
              : filteredRepositories.map((repo) => (
              <button key={repo.id} className={`repo-list-item ${String(repo.id) === String(selectedId) ? "selected" : ""}`} onClick={() => onSelect(String(repo.id))}>
                <div className="repo-icon small"><Github size={16} /></div><div className="repo-list-copy"><strong>{getRepoName(repo)}</strong><span>{repo.github_url}</span></div><StatusPill status={repo.ingestion_status} />
              </button>
            ))}
          </div>
          <div className="repo-detail-panel">
            {(() => {
              const repo = repositories.find((item) => String(item.id) === String(selectedId)) || repositories[0];
              return repo ? <>
                <div className="detail-top"><div className="repo-icon large"><Github size={23} /></div><StatusPill status={repo.ingestion_status} /></div>
                <h2>{getRepoName(repo)}</h2><a className="external-link" href={repo.github_url} target="_blank" rel="noreferrer">{repo.github_url} <ArrowUpRight size={13} /></a>
                <div className="detail-stats"><div><strong>{repo.scanned_files ?? 0}</strong><span>Scanned files</span></div><div><strong>{repo.parsed_files ?? 0}</strong><span>Parsed files</span></div><div><strong>{repo.total_chunks ?? 0}</strong><span>Code chunks</span></div></div>
                {repo.ingestion_error && <div className="inline-warning"><AlertCircle size={15} /> {repo.ingestion_error}</div>}
                <div className="detail-actions"><button className="button button-primary" disabled={busy === "ingest" || repo.ingestion_status === "processing"} onClick={onIngest}>{busy === "ingest" || repo.ingestion_status === "processing" ? <LoaderCircle className="spin" size={15} /> : <Zap size={15} />} {busy === "ingest" || repo.ingestion_status === "processing" ? "Indexing…" : repo.ingestion_status === "completed" ? "Re-index repository" : "Start indexing"}</button></div>
                <p className="detail-note"><CircleHelp size={14} /> {repo.ingestion_status === "completed" ? "Re-index after pushing code changes to GitHub. Your existing index is preserved if ingestion fails." : "Indexing clones the repository, parses supported files, and prepares code for AI search."}</p>
              </> : null;
            })()}
          </div>
        </div>
      )}
    </>
  );
}

function ChatPage({ repo, messages, setMessages, onNavigate }) {
  const [question, setQuestion] = useState("");
  const [sending, setSending] = useState(false);
  const [error, setError] = useState("");

  async function sendQuestion(event) {
    event?.preventDefault();
    if (!repo || repo.ingestion_status !== "completed" || !question.trim() || sending) return;
    const prompt = question.trim();
    setQuestion("");
    setError("");
    setMessages((current) => [...current, { role: "user", content: prompt }]);
    setSending(true);
    try {
      const result = await api.askRepository(repo.id, prompt);
      setMessages((current) => [...current, { role: "assistant", content: result }]);
    } catch (err) {
      setError(getErrorMessage(err));
      setQuestion(prompt);
      setMessages((current) => current.slice(0, -1));
    } finally {
      setSending(false);
    }
  }

  return (
    <>
      <PageHeading eyebrow="AI ASSISTANT" title="Ask your codebase." description="Get contextual answers grounded in your indexed repository." />
      <div className="chat-workspace">
        <div className="chat-topline"><div className="chat-repo"><div className="repo-icon small"><Github size={15} /></div><div><strong>{repo ? getRepoName(repo) : "No repository selected"}</strong><span>{repo ? `${repo.github_url} · ${repo.ingestion_status === "completed" ? "indexed" : "not indexed"}` : "Connect a repository first"}</span></div></div><div className="model-chip"><span className="model-dot" /> GPT-4o-mini</div></div>
        <div className="chat-messages">
          {!repo ? <EmptyState icon={Github} title="No repository selected" description="Connect a repository first, then choose it from the active repository selector." action={<button className="button button-primary" onClick={() => onNavigate("repositories")}>Go to repositories</button>} /> : repo.ingestion_status !== "completed" ? (
            <EmptyState
              icon={Boxes}
              title="This repository isn't indexed yet"
              description="Index the repository before asking questions. CodeMind needs searchable code chunks to ground its answers."
              action={<button className="button button-primary" onClick={() => onNavigate("repositories")}>Open repository and index</button>}
            />
          ) : messages.length === 0 ? (
            <div className="chat-welcome"><div className="chat-welcome-icon"><Bot size={25} /></div><h2>Let's dig into your code.</h2><p>Ask a question about architecture, functions, dependencies, or implementation details.</p><div className="prompt-suggestions">{["Explain the overall architecture", "Where is authentication handled?", "Trace the repository ingestion flow"].map((item) => <button key={item} onClick={() => setQuestion(item)}>{item}<ArrowUpRight size={13} /></button>)}</div></div>
          ) : messages.map((message, index) => (
            <div className={`message-row ${message.role}`} key={index}><div className={`message-avatar ${message.role}`}>{message.role === "user" ? "YOU" : <Bot size={17} />}</div><div className={`message-bubble ${message.failed ? "failed" : ""}`}><div className="message-role">{message.role === "user" ? "You" : "CodeMind AI"}</div><ResponseContent value={message.content} /></div></div>
          ))}
          {sending && <div className="message-row assistant"><div className="message-avatar assistant"><Bot size={17} /></div><div className="message-bubble"><div className="message-role">CodeMind AI</div><div className="typing-indicator"><i /><i /><i /> Thinking through your code…</div></div></div>}
        </div>
        <form className="chat-composer" onSubmit={sendQuestion}><div className="composer-tools"><span><Sparkles size={13} /> Grounded in indexed source code</span><span>Enter to send</span></div><div className="composer-input"><textarea value={question} onChange={(e) => setQuestion(e.target.value)} placeholder={repo ? repo.ingestion_status === "completed" ? "Ask about architecture, functions, dependencies…" : "Index this repository to start asking questions…" : "Select a repository to begin…"} disabled={!repo || repo.ingestion_status !== "completed" || sending} rows={2} onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); sendQuestion(); } }} /><button className="send-button" type="submit" aria-label="Send question" disabled={!repo || repo.ingestion_status !== "completed" || !question.trim() || sending}>{sending ? <LoaderCircle className="spin" size={17} /> : <Send size={17} />}</button></div></form>
      </div>
      {error && <div className="subtle-error">{error}</div>}
    </>
  );
}

function ResponseContent({ value }) {
  if (typeof value === "string") return <p className="response-text">{value}</p>;
  if (!value || typeof value !== "object") return <pre className="json-block">{String(value)}</pre>;
  const answer = value.answer ?? value.response ?? value.result ?? value.message;
  const sources = value.sources ?? value.references ?? value.citations;
  return <div className="response-content">
    {answer ? <p className="response-text">{String(answer)}</p> : <pre className="json-block">{JSON.stringify(value, null, 2)}</pre>}
    {Array.isArray(sources) && sources.length > 0 && <div className="source-list"><div className="source-heading">SOURCES</div>{sources.map((source, i) => <div className="source-item" key={i}><FileCode2 size={14} /><span>{source.file_path || source.path || source.file || "Source file"}{source.line_start ? ` · L${source.line_start}${source.line_end ? `–${source.line_end}` : ""}` : ""}</span>{source.symbol && <code>{source.symbol}</code>}</div>)}</div>}
  </div>;
}

function AnalysisPage({ repo, analysis, loading, onRefresh, onNavigate }) {
  const [graphTab, setGraphTab] = useState("dependencies");
  if (!repo) return <EmptyState icon={Github} title="Select a repository" description="Add a repository before exploring code intelligence." />;
  const summary = analysis?.summary || analysis?.diagnostics || {};
  const depGraph = analysis?.dependency_graph;
  const callGraph = analysis?.call_graph;
  const graph = graphTab === "dependencies" ? depGraph : callGraph;
  return (
    <>
      <PageHeading eyebrow="STATIC ANALYSIS" title="Code intelligence" description={`Explore the structure and relationships inside ${getRepoName(repo)}.`}
        action={<button className="button button-secondary" onClick={onRefresh} disabled={loading}>{loading ? <LoaderCircle className="spin" size={15} /> : <RefreshCw size={15} />} Refresh analysis</button>} />
      {loading ? <LoadingState label="Analyzing repository structure…" /> : !analysis ? (
        <EmptyState icon={Network} title="Analysis not available" description="Make sure this repository has been indexed, then try refreshing the analysis." action={<button className="button button-primary" onClick={onRefresh}>Run analysis</button>} />
      ) : <>
        <div className="stats-grid analysis-stats">
          <StatCard label="Python files" value={summary.total_files ?? summary.scanned_files ?? "—"} icon={FileCode2} hint="Files discovered" />
          <StatCard label="Functions" value={summary.total_functions ?? "—"} icon={Braces} hint="Function definitions" />
          <StatCard label="Classes" value={summary.total_classes ?? "—"} icon={Boxes} hint="Class definitions" />
          <StatCard label="Call resolution" value={summary.resolution_rate != null ? `${Number(summary.resolution_rate).toFixed(1)}%` : "—"} icon={Activity} hint="Resolved internal calls" />
        </div>
        <div className="graph-panel">
          <div className="graph-toolbar"><div><h2>Repository graph</h2><p>Visual map of code relationships.</p></div><div className="segmented-control"><button className={graphTab === "dependencies" ? "selected" : ""} onClick={() => setGraphTab("dependencies")}><Network size={14} /> Dependencies</button><button className={graphTab === "calls" ? "selected" : ""} onClick={() => setGraphTab("calls")}><GitBranch size={14} /> Call graph</button></div></div>
          {graph ? <GraphView graph={graph} /> : <div className="graph-empty">Graph data was not returned by the analysis endpoint.</div>}
        </div>
        <div className="analysis-bottom-grid">
          <div className="data-panel"><div className="panel-heading"><strong>Analysis summary</strong><span>API response</span></div><pre className="json-block compact">{JSON.stringify(summary, null, 2)}</pre></div>
          <div className="data-panel"><div className="panel-heading"><strong>Explore further</strong><span>Tools</span></div><button className="explore-link" onClick={() => onNavigate("impact")}><Workflow size={16} /><span><strong>Impact explorer</strong><small>Find affected files and callers</small></span><ArrowUpRight size={15} /></button><button className="explore-link" onClick={() => onNavigate("trace")}><GitBranch size={16} /><span><strong>Execution trace</strong><small>Follow function call paths</small></span><ArrowUpRight size={15} /></button></div>
        </div>
      </>}
    </>
  );
}

function ImpactPage({ repo }) {
  const [kind, setKind] = useState("file");
  const [target, setTarget] = useState("");
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function runImpact(event) {
    event.preventDefault();
    if (!repo || !target.trim()) return;
    setLoading(true); setError(""); setResult(null);
    try {
      const data = kind === "file" ? await api.getFileImpact(repo.id, target.trim()) : await api.getFunctionImpact(repo.id, target.trim());
      setResult(data);
    } catch (err) { setError(getErrorMessage(err)); }
    finally { setLoading(false); }
  }

  return <>
    <PageHeading eyebrow="DEPENDENCY ANALYSIS" title="Impact explorer" description="Discover what depends on a file or calls a function before you change it." />
    {!repo ? <EmptyState icon={Github} title="Select a repository" description="Connect a repository to run impact analysis." /> : <div className="tool-layout">
      <form className="tool-card" onSubmit={runImpact}>
        <div className="tool-card-icon"><Workflow size={20} /></div><h2>Analyze impact</h2><p>Enter a repository-relative file path or function identifier.</p>
        <div className="field-label">ANALYSIS TARGET</div><div className="segmented-control full"><button type="button" className={kind === "file" ? "selected" : ""} onClick={() => { setKind("file"); setResult(null); }}>File impact</button><button type="button" className={kind === "function" ? "selected" : ""} onClick={() => { setKind("function"); setResult(null); }}>Function impact</button></div>
        <label className="field-label" htmlFor="impact-target">{kind === "file" ? "FILE PATH" : "FUNCTION ID"}</label><input id="impact-target" className="text-input" value={target} onChange={(e) => setTarget(e.target.value)} placeholder={kind === "file" ? "app/services/ingestion_service.py" : "app.services.ingest_codebase"} />
        <button className="button button-primary full-button" disabled={loading || !target.trim()}>{loading ? <LoaderCircle className="spin" size={15} /> : <Search size={15} />} Analyze impact</button>
      </form>
      <div className="tool-result">{error ? <div className="alert alert-error"><AlertCircle size={16} />{error}</div> : result ? <ResultViewer value={result} /> : <EmptyState icon={Network} title="Impact results appear here" description="Run an analysis to see direct and indirect relationships." />}</div>
    </div>}
  </>;
}

function TracePage({ repo }) {
  const [functionId, setFunctionId] = useState("");
  const [depth, setDepth] = useState(5);
  const [nodes, setNodes] = useState(100);
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function runTrace(event) {
    event.preventDefault();
    if (!repo || !functionId.trim()) return;
    setLoading(true); setError(""); setResult(null);
    try { setResult(await api.traceFunction(repo.id, functionId.trim(), depth, nodes)); }
    catch (err) { setError(getErrorMessage(err)); }
    finally { setLoading(false); }
  }

  return <>
    <PageHeading eyebrow="CALL GRAPH EXPLORATION" title="Execution trace" description="Follow function calls from a starting point with bounded depth and node limits." />
    {!repo ? <EmptyState icon={Github} title="Select a repository" description="Connect a repository to trace its execution flow." /> : <div className="tool-layout">
      <form className="tool-card" onSubmit={runTrace}>
        <div className="tool-card-icon"><GitBranch size={20} /></div><h2>Trace a function</h2><p>Provide the exact function ID from your call graph analysis.</p>
        <label className="field-label" htmlFor="trace-function">FUNCTION ID</label><input id="trace-function" className="text-input" value={functionId} onChange={(e) => setFunctionId(e.target.value)} placeholder="package.module.function_name" />
        <div className="range-fields"><label><span className="field-label">MAX DEPTH</span><input type="number" min="1" max="10" value={depth} onChange={(e) => setDepth(Math.min(10, Math.max(1, Number(e.target.value))))} /></label><label><span className="field-label">MAX NODES</span><input type="number" min="1" max="500" value={nodes} onChange={(e) => setNodes(Math.min(500, Math.max(1, Number(e.target.value))))} /></label></div>
        <button className="button button-primary full-button" disabled={loading || !functionId.trim()}>{loading ? <LoaderCircle className="spin" size={15} /> : <GitBranch size={15} />} Trace execution</button>
      </form>
      <div className="tool-result">{error ? <div className="alert alert-error"><AlertCircle size={16} />{error}</div> : result ? <ResultViewer value={result} /> : <EmptyState icon={GitBranch} title="Execution path appears here" description="Enter a function ID to inspect its bounded call tree." />}</div>
    </div>}
  </>;
}

function ResultViewer({ value }) {
  return <div className="data-panel result-panel"><div className="panel-heading"><strong>Analysis result</strong><span>JSON</span></div><pre className="json-block">{JSON.stringify(value, null, 2)}</pre></div>;
}

function CreateRepositoryModal({ onClose, onSubmit, busy }) {
  const [name, setName] = useState("");
  const [url, setUrl] = useState("");
  const [formError, setFormError] = useState("");
  function submit(event) {
    event.preventDefault();
    if (name.trim().length < 3) return setFormError("Repository name must contain at least 3 characters.");
    try { const parsed = new URL(url); if (parsed.protocol !== "https:" || parsed.hostname !== "github.com") throw new Error(); }
    catch { return setFormError("Enter a valid https://github.com/owner/repository URL."); }
    setFormError("");
    onSubmit({ name: name.trim(), github_url: url.trim() });
  }
  return <div className="modal-backdrop" onMouseDown={(e) => { if (e.target === e.currentTarget) onClose(); }}><div className="modal-card"><div className="modal-header"><div><div className="eyebrow">NEW CONNECTION</div><h2>Connect a repository</h2></div><button className="icon-button" onClick={onClose}><X size={18} /></button></div><p className="modal-description">Add a GitHub repository to your CodeMind workspace. The backend will clone it when you start indexing.</p><form onSubmit={submit}><label className="field-label" htmlFor="repo-name">DISPLAY NAME</label><input id="repo-name" className="text-input" value={name} onChange={(e) => setName(e.target.value)} placeholder="My awesome project" autoFocus /><label className="field-label" htmlFor="repo-url">GITHUB REPOSITORY URL</label><input id="repo-url" className="text-input" value={url} onChange={(e) => setUrl(e.target.value)} placeholder="https://github.com/owner/repository" />{formError && <div className="form-error">{formError}</div>}<div className="modal-actions"><button type="button" className="button button-secondary" onClick={onClose}>Cancel</button><button className="button button-primary" disabled={busy}>{busy ? <LoaderCircle className="spin" size={15} /> : <Plus size={15} />} Add repository</button></div></form></div></div>;
}

function SettingsPage() {
  const apiUrl = import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000";
  return <>
    <PageHeading eyebrow="CONFIGURATION" title="Settings" description="Frontend connection details for your local CodeMind environment." />
    <div className="data-panel settings-panel"><div className="panel-heading"><strong>Backend connection</strong><span className="status-pill completed">CONFIGURED</span></div><div className="setting-row"><div><strong>API base URL</strong><span>Configured through VITE_API_BASE_URL</span></div><code>{apiUrl}</code></div><div className="setting-row"><div><strong>HTTP client</strong><span>Native browser Fetch API</span></div><code>fetch()</code></div><div className="setting-row"><div><strong>Authentication</strong><span>No authentication flow is currently configured in this frontend.</span></div><span className="muted">Not configured</span></div></div>
  </>;
}

function LoadingState({ label }) {
  return <div className="loading-state"><LoaderCircle className="spin" size={19} /> {label}</div>;
}

export default App;

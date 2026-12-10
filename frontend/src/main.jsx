import { historyRows } from "./history.mjs";
import Translation from "./Translation.jsx";
import React, { useState, useEffect, useRef } from "react";
import { createRoot } from "react-dom/client";
import {
  LayoutDashboard,
  ArrowRight,
  Moon,
  Sun,
  Clock,
  AlignLeft,
  Pause,
  Play,
  AudioLines,
  Mic,
  Square,
  Search,
  Plus,
  Trash2,
  Copy,
  Download,
  History,
  Check,
  FileText,
} from "lucide-react";
import "./style.css";
const blank = { title: "", content: "", seconds: 0 };
const clock = (n) =>
  [Math.floor(n / 60), n % 60].map((x) => String(x).padStart(2, "0")).join(":");
async function api(path = "", method = "GET", body) {
  const r = await fetch("/api/notes" + path, {
    method,
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!r.ok)
    throw Error(
      "Could not " +
        method.toLowerCase() +
        " transcript. Check the server and try again.",
    );
  return r.json();
}
function App() {
  const [notes, list] = useState([]),
    [n, set] = useState(blank),
    [q, search] = useState(""),
    [phase, status] = useState(""),
    [lang, language] = useState("mix"),
    [msg, say] = useState(""),
    [dirty, mark] = useState(false);
  const recorder = useRef(),
    editor = useRef();
  const [dark, theme] = useState(localStorage.theme === "dark"),
    [paused, pause] = useState(false),
    [page, go] = useState("Dashboard"),
    [samples, trail] = useState([]),
    [saving, writing] = useState(false);
  const hold = useRef(false);
  useEffect(() => {
    document.body.classList.toggle("dark", dark);
    localStorage.theme = dark ? "dark" : "light";
  }, [dark]);
  const [loading, load] = useState(true),
    [historyError, problem] = useState("");
  const busy = saving || !!phase || loading;
  async function refreshHistory() {
    load(true);
    problem("");
    try {
      const rows = await api();
      list(rows);
    } catch {
      problem(
        "Could not load history. Check the server and database, then retry.",
      );
    } finally {
      load(false);
    }
  }
  useEffect(() => {
    refreshHistory();
  }, []);
  useEffect(() => {
    function warn(e) {
      if (busy || dirty) e.preventDefault();
    }
    window.addEventListener("beforeunload", warn);
    return () => window.removeEventListener("beforeunload", warn);
  }, [busy, dirty]);
  function select(row) {
    if (!dirty || confirm("Discard unsaved edits?")) {
      go("Dashboard");
      search("");
      set(row);
      window.scrollTo(0, 0);
      mark(false);
      say("");
    }
  }
  function edit(p) {
    set((old) => ({ ...old, ...p }));
    mark(true);
    say("");
  }
  async function save(row) {
    writing(true);
    const title = row.title.trim() || row.content.trim().slice(0, 54);
    try {
      const body = { title, content: row.content, seconds: row.seconds };
      const saved = row.id
        ? (await api("/" + row.id, "PUT", body), { ...row, ...body })
        : await api("", "POST", body);
      set(saved);
      list((old) => [saved, ...old.filter((x) => x.id !== saved.id)]);
      mark(false);
      say("Saved to history");
    } catch (e) {
      say(e.message);
      mark(true);
    } finally {
      writing(false);
    }
  }
  async function remove() {
    if (!confirm("Permanently delete this transcript?")) return;
    try {
      await api("/" + n.id, "DELETE");
      list(notes.filter((x) => x.id !== n.id));
      set(blank);
      mark(false);
      say("Deleted");
    } catch (e) {
      say(e.message);
    }
  }
  async function record() {
    status("Connecting");
    say("");
    let stream,
      ctx,
      ws,
      timer,
      seconds = n.seconds,
      confirmed = n.content.trim(),
      text = confirmed,
      ended = false;
    function release() {
      clearInterval(timer);
      hold.current = false;
      pause(false);
      trail([]);
      stream?.getTracks().forEach((t) => t.stop());
      if (ctx && ctx.state !== "closed") ctx.close();
    }
    function fail(reason) {
      if (ended) return;
      ended = true;
      release();
      ws?.close();
      status("");
      say(reason);
    }
    try {
      ctx = new AudioContext({ sampleRate: 16000 });
      await ctx.resume();
      stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      await ctx.audioWorklet.addModule("/capture.js");
      const node = new AudioWorkletNode(ctx, "capture");
      ws = new WebSocket(
        (location.protocol === "https:" ? "wss://" : "ws://") +
          location.host +
          "/live?lang=" +
          lang,
      );
      recorder.current = () => {
        status("Finishing");
        node.port.postMessage("flush");
      };
      node.port.onmessage = ({ data }) => {
        if (ws.readyState !== 1) return;
        if (!data) {
          release();
          ws.send("stop");
          return;
        }
        if (hold.current) return;
        trail((a) => [...a.slice(-77), Math.min(1, Math.max(...data) / 7000)]);
        ws.send(data.buffer);
      };
      ws.onopen = () => {
        status("Recording");
        ctx
          .createMediaStreamSource(stream)
          .connect(node)
          .connect(ctx.destination);
        timer = setInterval(() => {
          if (hold.current) return;
          seconds++;
          set((old) => ({ ...old, seconds }));
          if (seconds - n.seconds >= 600) recorder.current();
        }, 1000);
      };
      ws.onmessage = (e) => {
        const m = JSON.parse(e.data);
        if (m.error) return fail(m.error);
        if (!m.final && !m.text) return;
        text = [confirmed, m.text].filter(Boolean).join(" ");
        if (m.final) confirmed = text;
        set({ ...n, content: text, seconds });
        mark(true);
        requestAnimationFrame(() => {
          editor.current.scrollTop = editor.current.scrollHeight;
        });
        if (m.done) {
          ended = true;
          release();
          if (text !== n.content.trim())
            save({ ...n, content: text, seconds }).finally(() => status(""));
          else {
            status("");
            say(
              "No new speech detected. Try speaking closer to the microphone.",
            );
            set(n);
            mark(dirty);
          }
        }
      };
      ws.onclose = () =>
        fail(
          "Transcription interrupted. Check the model and server, then save any visible text.",
        );
    } catch (e) {
      fail(
        "Microphone unavailable. Use localhost or HTTPS and allow microphone access.",
      );
    }
  }
  const history = page === "History";
  const [order, setOrder] = useState("newest");
  const [day, setDay] = useState("");
  const filtered = historyRows(notes, q, history ? day : "", history ? order : "newest");
  const hasFilter = Boolean(q.trim() || (history && day));
  const duration = notes.reduce((a, x) => a + x.seconds, 0);
  const stats = [
    [FileText, "Transcripts", notes.length],
    [Clock, "Recorded time", clock(duration)],
    [
      AlignLeft,
      "Words captured",
      notes
        .reduce((a, x) => a + x.content.trim().split(/\s+/).length, 0)
        .toLocaleString(),
    ],
  ];
  function navigate(p) {
    search("");
    go(p);
    if (p === "History") refreshHistory();
    window.scrollTo(0, 0);
  }
  return (
    <>
    {!history && n.content.trim() && (
      <div className="transcript-print">
        <div className="print-brand">VoxScript AI / Transcript</div>
        <h1 dir="auto">{n.title.trim() || "Untitled transcript"}</h1>
        <div className="print-details">
          {n.created ? "Created" : "Exported"} {new Date(n.created || Date.now()).toLocaleDateString("en-IN", {
            day: "numeric", month: "long", year: "numeric",
          })} · {clock(n.seconds)} · {n.content.trim().split(/\s+/).length} words
        </div>
        <div className="print-text" dir="auto">{n.content}</div>
      </div>
    )}
    <div className="shell">
      <nav>
        <b>
          <AudioLines />
          VoxScript
        </b>
        <small>Workspace</small>
        {[
          [LayoutDashboard, "Dashboard"],
          [History, "History"],
        ].map(([Icon, p]) => (
          <button
            key={p}
            className={p === page ? "selected" : ""}
            disabled={busy}
            onClick={() => navigate(p)}
          >
            <Icon />
            {p}
          </button>
        ))}
        <button
          className="mode"
          aria-label="Toggle theme"
          onClick={() => theme(!dark)}
        >
          {dark ? <Sun /> : <Moon />}
          <span>{dark ? "Light" : "Dark"} mode</span>
        </button>
      </nav>
      <div className="body">
        <header>
          <h1>{page}</h1>
          <button
            className="primary"
            disabled={busy}
            onClick={() => select(blank)}
          >
            <Plus />
            New transcript
          </button>
        </header>
        <div className="stats">
          {stats.map(([Icon, title, value]) => (
            <div key={title}>
              <Icon />
              <div>
                <span>{title}</span>
                <strong>{value}</strong>
              </div>
            </div>
          ))}
        </div>
        <main className={history ? "wide" : ""}>
          {!history && (
            <section>
              <div className="sound">
                <div className="row">
                  <em>{paused ? "Paused" : phase || "Ready to record"}</em>
                  <select
                    aria-label="Language"
                    disabled={busy}
                    value={lang}
                    onChange={(e) => language(e.target.value)}
                  >
                    <option value="mix">Hindi + English</option>
                    <option value="auto">Auto-detect</option>
                    <option value="hi">Hindi</option>
                    <option value="en">English</option>
                    <option value="kn">Kannada</option>
                  </select>
                </div>
                <strong>{clock(n.seconds)}</strong>
                <div className="wave">
                  {Array.from({ length: 78 }, (_, i) => (
                    <i
                      key={i}
                      style={{
                        height:
                          phase === "Recording"
                            ? 4 + 60 * (samples[i + samples.length - 78] || 0)
                            : 4 +
                              42 *
                                Math.sin((i * Math.PI) / 77) ** 2 *
                                (0.18 +
                                  0.82 *
                                    Math.abs(
                                      Math.sin(i * 1.86) * Math.cos(i * 0.19),
                                    )),
                      }}
                    />
                  ))}
                </div>
                <div className="actions">
                  <button
                    disabled={busy && phase !== "Recording"}
                    onClick={phase === "Recording" ? recorder.current : record}
                  >
                    {phase ? <Square /> : <Mic />}
                    {phase === "Recording"
                      ? "Stop recording"
                      : phase || "Start recording"}
                  </button>
                  {phase === "Recording" && (
                    <button
                      onClick={() => {
                        hold.current = !hold.current;
                        pause(hold.current);
                      }}
                    >
                      {paused ? <Play /> : <Pause />}
                      {paused ? "Resume" : "Pause"}
                    </button>
                  )}
                </div>
                <p>
                  {phase
                    ? "Audio is processed on the server. Only text and metadata are saved."
                    : n.id
                      ? "Recording will append to this transcript. Choose New transcript to start fresh."
                      : "Speak naturally. Your transcript saves when you stop."}
                </p>
              </div>
              <article>
                <div className="row">
                  <input
                    aria-label="Title"
                    maxLength={120}
                    placeholder="Untitled transcript"
                    value={n.title}
                    onChange={(e) => edit({ title: e.target.value })}
                    disabled={busy}
                  />
                  <div className="tools">
                    <button
                      title="Copy text"
                      disabled={!n.content}
                      onClick={() =>
                        navigator.clipboard
                          .writeText(n.content)
                          .then(() => say("Copied"))
                          .catch(() => say("Select the text and press Ctrl+C"))
                      }
                    >
                      <Copy />
                    </button>
                    <a
                      title="Download TXT"
                      download="transcript.txt"
                      href={
                        "data:text/plain;charset=utf-8," +
                        encodeURIComponent(n.content)
                      }
                    >
                      <Download />
                    </a>
                    {n.id && (
                      <button
                        title="Delete transcript"
                        disabled={busy}
                        onClick={remove}
                      >
                        <Trash2 />
                      </button>
                    )}
                  </div>
                </div>
                <textarea
                  ref={editor}
                  maxLength={100000}
                  readOnly={busy}
                  value={n.content}
                  onChange={(e) => edit({ content: e.target.value })}
                  aria-label="Transcript"
                  placeholder="Live text will appear here. You can also type or paste a note."
                />
                <div className="row">
                  <span>
                    {n.content.trim().split(/\s+/).filter(Boolean).length} words{" "}
                    {dirty ? " · Unsaved" : ""}
                  </span>
                  <button
                    className="primary"
                    disabled={busy || !n.content.trim()}
                    onClick={() => save(n)}
                  >
                    <Check />
                    Save transcript
                  </button>
                </div>
                <div className="pdf-export">
                  <button type="button" className="link"
                    disabled={busy || !n.content.trim()}
                    onClick={() => window.print()}>
                    <FileText aria-hidden="true" /> Export PDF
                  </button>
                  <span>Choose “Save as PDF” in the print dialog.</span>
                </div>
                <Translation
                  key={n.id || "draft"}
                  text={n.content}
                  busy={busy}
                />
              </article>
              <p role="status">{msg}</p>
            </section>
          )}
          <aside>
            <div className="row">
              <h2>{history ? "All transcripts" : "Recent transcripts"}</h2>
              {!history && (
                <button
                  className="link"
                  disabled={busy}
                  onClick={() => navigate("History")}
                >
                  View all <ArrowRight />
                </button>
              )}
            </div>
            <label>
              <Search />
              <input
                type="search"
                placeholder="Search transcripts"
                value={q}
                onChange={(e) => search(e.target.value)}
              />
            </label>
            {history && (
              <div className="history-tools">
                <div>
                  <label htmlFor="history-order">Sort by</label>
                  <select id="history-order" value={order} onChange={e => setOrder(e.target.value)}>
                    <option value="newest">Newest first</option>
                    <option value="oldest">Oldest first</option>
                    <option value="title">Title A–Z</option>
                    <option value="longest">Longest first</option>
                    <option value="shortest">Shortest first</option>
                  </select>
                </div>
                <div>
                  <label htmlFor="history-day">Date created</label>
                  <input id="history-day" type="date" value={day} onChange={e => setDay(e.target.value)} />
                </div>
                <button className="link" onClick={() => {
                  search("");
                  setDay("");
                  setOrder("newest");
                }}>Reset filters</button>
                {!loading && !historyError && <span role="status">{filtered.length} of {notes.length} transcripts</span>}
              </div>
            )}
            <button className="link" disabled={busy} onClick={refreshHistory}>
              {loading ? "Loading history…" : "Refresh history"}
            </button>
            {historyError && <p role="alert">{historyError}</p>}
            {!loading && !historyError && !filtered.length && (
              <center>
                <FileText />
                <h3>{hasFilter ? "No matches" : "No transcripts for this browser"}</h3>
                {hasFilter
                  ? "Try another search or clear the filters."
                  : "Use the same browser profile and web address you recorded with."}
              </center>
            )}
            {filtered.slice(0, history ? undefined : 5).map((x) => (
              <button
                className={"entry " + (n.id === x.id ? "active" : "")}
                key={x.id}
                disabled={busy}
                onClick={() => select(x)}
              >
                <strong>{x.title}</strong>
                {history && <p>{x.content}</p>}
                <span>
                  {new Date(x.created).toLocaleDateString("en-IN", {
                    day: "numeric",
                    month: "short",
                    year: "numeric",
                  })}{" "}
                  · {clock(x.seconds)}
                </span>
              </button>
            ))}
          </aside>
        </main>
      </div>
    </div>
    </>
  );
}
createRoot(document.getElementById("root")).render(<App />);

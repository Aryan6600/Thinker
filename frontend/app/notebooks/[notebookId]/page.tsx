"use client";

import Link from "next/link";
import { Suspense, useEffect, useRef, useState } from "react";
import type { FormEvent } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { useParams, useRouter } from "next/navigation";
import { backendUrl } from "../../lib/backend";
import styles from "../../page.module.css";

type ChatMessage = { role: "user" | "assistant"; content: string };
type Notebook =
  | { id: string; name: string; created_at?: string }
  | [string, string, string?];
type Upload = {
  id: string;
  filename: string;
  size: number;
  type: string;
  created_at?: string;
};

function notebookIdValue(notebook: Notebook) {
  return Array.isArray(notebook) ? notebook[0] : notebook.id;
}

function notebookName(notebook: Notebook) {
  return Array.isArray(notebook) ? notebook[1] : notebook.name;
}

function NotebookPage() {
  const params = useParams<{ notebookId: string }>();
  const router = useRouter();
  const notebookId = decodeURIComponent(params.notebookId);
  const [history, setHistory] = useState<ChatMessage[]>([]);
  const [uploads, setUploads] = useState<Upload[]>([]);
  const [notebooks, setNotebooks] = useState<Notebook[]>([]);
  const [prompt, setPrompt] = useState("");
  const [streaming, setStreaming] = useState(false);
  const [status, setStatus] = useState("");
  const [titleDraft, setTitleDraft] = useState("");
  const [editingTitle, setEditingTitle] = useState(false);
  const [titleStatus, setTitleStatus] = useState("");
  const messagesEnd = useRef<HTMLDivElement>(null);

  const currentNotebookName =
    notebookName(
      notebooks.find((item) => notebookIdValue(item) === notebookId) ??
        [notebookId, notebookId],
    );

  useEffect(() => {
    setTitleDraft(currentNotebookName);
  }, [currentNotebookName]);

  async function loadData(cancelled: boolean = false,targetNotebookId: string) {
    if(cancelled) return;
    const [historyResponse, uploadsResponse, notebooksResponse] = await Promise.all([
      fetch(backendUrl(`/chat_history?notebook_id=${encodeURIComponent(targetNotebookId)}`)),
      fetch(backendUrl(`/uploaded_files?notebook_id=${encodeURIComponent(targetNotebookId)}`)),
      fetch(backendUrl("/notebooks/all")),
    ]);

    if (historyResponse.ok) {
      const data = await historyResponse.json();
      setHistory(Array.isArray(data) ? data : []);
    }
    if (uploadsResponse.ok) {
      const data = await uploadsResponse.json();
      setUploads(
        Array.isArray(data)
          ? data.filter(
              (upload): upload is Upload =>
                typeof upload === "object" &&
                upload !== null &&
                typeof (upload as Upload).filename === "string",
            )
          : [],
      );
    }
    if (notebooksResponse.ok) {
      const data = await notebooksResponse.json();
      return data
    }
  }

  useEffect(() => {
    let cancelled = false;
    async function run() {
      try {
        const data = await loadData(cancelled,notebookId);
        if (!cancelled) {
          setNotebooks(Array.isArray(data) ? data : []);
        }
      } catch (err) {
        if (!cancelled) {
          setNotebooks([]);
        }
        console.error("Could not load notebooks:", err);
      }
    }
    run();
    return () => {
      cancelled = true;
    };
  }, [notebookId]);

  useEffect(() => {
    messagesEnd.current?.scrollIntoView({ behavior: "smooth" });
  }, [history]);

  async function createNotebook() {
    const response = await fetch(backendUrl("/notebooks/new"));
    if (!response.ok) return;
    const data = await response.json();
    router.push(`/notebooks/${encodeURIComponent(data.id)}`);
  }

  async function saveTitle() {
    const newTitle = titleDraft.trim();
    if (!newTitle) {
      setTitleDraft(currentNotebookName);
      setEditingTitle(false);
      return;
    }

    setTitleStatus("Saving...");
    const response = await fetch(backendUrl("/notebooks/update/title"), {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ notebook_id: notebookId, new_title: newTitle }),
    });
    if (!response.ok) {
      setTitleDraft(currentNotebookName);
      setTitleStatus("Could not rename notebook.");
      setEditingTitle(false);
      return;
    }

    setNotebooks((current) =>
      current.map((notebook) =>
        notebookIdValue(notebook) === notebookId
          ? (Array.isArray(notebook)
              ? [notebook[0], newTitle]
              : { ...notebook, name: newTitle })
          : notebook,
      ),
    );
    setTitleStatus("");
    setEditingTitle(false);
  }

  async function uploadPdf(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    const formData = new FormData(form);
    formData.set("notebook_id", notebookId);
    setStatus("Uploading...");
    const response = await fetch(backendUrl("/upload"), {
      method: "POST",
      body: formData,
    });
    const data = await response.json().catch(() => ({}));
    if (!response.ok) {
      setStatus(data.detail ?? "Upload failed.");
      return;
    }
    setStatus(`Stored ${data.indexed_chunk_count ?? 0} chunks.`);
    form.reset();
    loadData(false, notebookId);
  }

  async function sendMessage(event: FormEvent) {
    event.preventDefault();
    const query = prompt.trim();
    if (!query || streaming) return;

    setHistory((current) => [...current, { role: "user", content: query }]);
    setHistory((current) => [...current, { role: "assistant", content: "" }]);
    setPrompt("");
    setStreaming(true);
    let assistant = "";

    try {
      const response = await fetch(backendUrl("/query"), {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ query, notebook_id: notebookId }),
      });
      if (!response.ok) throw new Error(await response.text());
      const reader = response.body?.getReader();
      if (!reader) throw new Error("Response stream unavailable.");
      const decoder = new TextDecoder();
      let buffer = "";

      while (true) {
        const { value, done } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });
        const events = buffer.split("\n\n");
        buffer = events.pop() ?? "";
        for (const event of events) {
          const line = event.split("\n").find((item) => item.startsWith("data:"));
          if (!line) continue;
          const data = line.slice(5).trim();
          if (data === "[DONE]") continue;
          try {
            const payload = JSON.parse(data);
            if (payload.content) {
              assistant += payload.content;
              setHistory((current) => {
                const updated = [...current];
                updated[updated.length - 1] = { role: "assistant", content: assistant };
                return updated;
              });
            }
          } catch {
            // Ignore non-content SSE events.
          }
        }
      }
    } catch (error) {
      setHistory((current) => {
        const updated = [...current];
        updated[updated.length - 1] = {
          role: "assistant",
          content: `Error: ${error instanceof Error ? error.message : "Request failed"}`,
        };
        return updated;
      });
    } finally {
      setStreaming(false);
    }
  }

  return (
    <main className={styles.detailPage}>
      <aside className={styles.detailSidebar}>
        <Link href="/" className={styles.brand}>Thinker</Link>
        <button type="button" className={styles.newChatButton} onClick={createNotebook}>
          + New notebook
        </button>
        <nav className={styles.notebookNav}>
          {notebooks.map((notebook) => {
            const id = notebookIdValue(notebook);
            return (
              <Link
                key={id}
                href={`/notebooks/${encodeURIComponent(id)}`}
                className={id === notebookId ? styles.activeNotebook : ""}
              >
                {notebookName(notebook)}
              </Link>
            );
          })}
        </nav>
      </aside>

      <section className={styles.detailChat}>
        <header className={styles.detailChatHeader}>
          <span>Chat</span>
          <i>·</i>
          {editingTitle ? (
            <input
              className={styles.titleInput}
              value={titleDraft}
              autoFocus
              onChange={(event) => setTitleDraft(event.target.value)}
              onKeyDown={(event) => {
                if (event.key === "Enter") {
                  event.preventDefault();
                  saveTitle();
                }
                if (event.key === "Escape") {
                  setTitleDraft(currentNotebookName);
                  setEditingTitle(false);
                }
              }}
              onBlur={() => saveTitle()}
              aria-label="Notebook title"
            />
          ) : (
            <button
              type="button"
              className={styles.titleButton}
              onClick={() => setEditingTitle(true)}
              title="Edit notebook title"
            >
              {currentNotebookName}
            </button>
          )}
          {titleStatus && <small className={styles.titleStatus}>{titleStatus}</small>}
          <b>⌄</b>
        </header>
        <div className={styles.detailMessages}>
          {history.length === 0 && (
            <div className={styles.assistantIntro}>
              <div className={styles.assistantAvatar}>LA</div>
              <h2>{currentNotebookName}</h2>
              <p>Notebook assistant</p>
            </div>
          )}
          {history.map((message, index) => (
            <div
              key={index}
              className={`${styles.detailMessage} ${styles[message.role]}`}
            >
              {message.role === "assistant" ? (
                <ReactMarkdown remarkPlugins={[remarkGfm]}>
                  {message.content}
                </ReactMarkdown>
              ) : (
                message.content
              )}
            </div>
          ))}
          <div ref={messagesEnd} />
        </div>
        <form className={styles.detailComposer} onSubmit={sendMessage}>
          <textarea
            value={prompt}
            onChange={(event) => setPrompt(event.target.value)}
            onKeyDown={(event) => {
              if (event.key === "Enter" && !event.shiftKey) {
                event.preventDefault();
                event.currentTarget.form?.requestSubmit();
              }
            }}
            placeholder="Ask this notebook..."
            disabled={streaming}
          />
          <button type="submit" disabled={streaming} aria-label="Send message" title="Send message">
            <span aria-hidden="true">↑</span>
          </button>
        </form>
      </section>

      <aside className={styles.filesSidebar}>
        <h2>Files</h2>
        {uploads.length > 0 ? (
          uploads.map((upload) => (
            <div className={styles.uploadItem} key={upload.id}>
              <strong>{upload.filename}</strong>
              {typeof upload.size === "number" ? (
                <div>{(upload.size / 1024).toFixed(1)} KB</div>
              ) : null}
            </div>
          ))
        ) : (
          <p className={styles.muted}>No uploaded files.</p>
        )}
        <form className={styles.detailUpload} onSubmit={uploadPdf}>
          <input
            id="pdf"
            name="file"
            type="file"
            accept=".pdf,application/pdf"
            required
            onChange={(event) => {
              if (event.currentTarget.files?.length) {
                event.currentTarget.form?.requestSubmit();
              }
            }}
          />
          <label htmlFor="pdf">Upload PDF</label>
          <small>{status}</small>
        </form>
        <section className={styles.outputSection}>
          <h2>Output</h2>
          <p className={styles.muted}>Output features coming soon.</p>
        </section>
      </aside>
    </main>
  );
}

export default function NotebookRoute() {
  return (
    <Suspense fallback={<main>Loading notebook...</main>}>
      <NotebookPage />
    </Suspense>
  );
}

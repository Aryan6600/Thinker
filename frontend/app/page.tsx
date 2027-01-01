"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { backendUrl } from "./lib/backend";
import styles from "./page.module.css";

type Notebook =
  | { id: string; name: string; created_at?: string }
  | [string, string, string?];

function notebookId(notebook: Notebook) {
  return Array.isArray(notebook) ? notebook[0] : notebook.id;
}

function notebookName(notebook: Notebook) {
  return Array.isArray(notebook) ? notebook[1] : notebook.name;
}

function notebookCreatedAt(notebook: Notebook) {
  if (Array.isArray(notebook)) return notebook[2];
  return notebook.created_at;
}

function formatCreatedAt(value: string | undefined) {
  if (!value) return "Created date unavailable";
  const isoValue = value.includes("T") ? value : value.replace(" ", "T") + "Z";
  const date = new Date(isoValue);
  if (Number.isNaN(date.getTime())) return value;
  return `Created ${new Intl.DateTimeFormat(undefined, {
    year: "numeric",
    month: "short",
    day: "numeric",
  }).format(date)}`;
}

export default function NotebooksPage() {
  const [notebooks, setNotebooks] = useState<Notebook[]>([]);
  const [creating, setCreating] = useState(false);
  const [error, setError] = useState("");

  async function loadNotebooks() {
    setError("");
    const response = await fetch(backendUrl("/notebooks/all"));
    if (!response.ok) {
      setError("Could not load notebooks.");
      return;
    }
    return await response.json();
  }

  useEffect(() => {

    let cancelled = false;

    async function run(){
      try{
        const data = await loadNotebooks();
        if(!cancelled){
          setNotebooks(Array.isArray(data) ? data : []);
        }
      }catch{
        if(!cancelled){
          setError("Could not load notebooks.");
        }
      }
    }
    run();
    return () => {
      cancelled = true;
    };
  }, []);

  async function createNotebook() {
    setCreating(true);
    setError("");
    try {
      const response = await fetch(backendUrl("/notebooks/new"));
      if (!response.ok) throw new Error("Could not create notebook.");
      await loadNotebooks();
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Could not create notebook.");
    } finally {
      setCreating(false);
    }
  }

  return (
    <main className={styles.notebooksPage}>
      <header className={styles.notebooksHeader}>
        <div>
          <p className={styles.eyebrow}>Thinker</p>
          <h1>Notebooks</h1>
        </div>
        <button type="button" onClick={createNotebook} disabled={creating}>
          {creating ? "Creating..." : "New notebook"}
        </button>
      </header>
      {error && <p className={styles.error}>{error}</p>}
      <section className={styles.notebookGrid}>
        {notebooks.map((notebook) => (
          <Link
            key={notebookId(notebook)}
            href={`/notebooks/${encodeURIComponent(notebookId(notebook))}`}
            className={styles.notebookCard}
          >
            <span>{notebookName(notebook)}</span>
            <small>{formatCreatedAt(notebookCreatedAt(notebook))}</small>
          </Link>
        ))}
        {notebooks.length === 0 && !error && (
          <p className={styles.empty}>No notebooks yet.</p>
        )}
      </section>
    </main>
  );
}

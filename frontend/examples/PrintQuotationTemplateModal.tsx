/**
 * Print quotation — choose template
 *
 * Use a single <select> dropdown for template choice (good for many options).
 * Do not use radio buttons or a range slider for this.
 *
 * Copy into your app and wire `onPrint` to merge HTML/CSS with quotation data
 * and call window.print() or your PDF flow.
 *
 * Templates: GET {apiBase}/api/print-formats/?document_type=quotation
 */

import { useCallback, useEffect, useState } from "react";

export type PrintFormat = {
  id: number;
  name: string;
  document_type: string;
  is_default: boolean;
  html: string;
  css: string;
};

type Props = {
  open: boolean;
  onClose: () => void;
  /** e.g. http://localhost:8000 — no trailing slash */
  apiBaseUrl: string;
  /** Called when user clicks Print with the selected template */
  onPrint: (template: PrintFormat) => void;
};

export function PrintQuotationTemplateModal({
  open,
  onClose,
  apiBaseUrl,
  onPrint,
}: Props) {
  const [templates, setTemplates] = useState<PrintFormat[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [selectedId, setSelectedId] = useState<string>("");

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const url = `${apiBaseUrl}/api/print-formats/?document_type=quotation`;
      const res = await fetch(url);
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = await res.json();
      const list: PrintFormat[] = data.results ?? data;
      setTemplates(Array.isArray(list) ? list : []);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load templates");
      setTemplates([]);
    } finally {
      setLoading(false);
    }
  }, [apiBaseUrl]);

  useEffect(() => {
    if (!open) return;
    void load();
  }, [open, load]);

  useEffect(() => {
    if (!open || templates.length === 0) return;
    const def = templates.find((t) => t.is_default);
    setSelectedId(String((def ?? templates[0]).id));
  }, [open, templates]);

  const selected = templates.find((t) => String(t.id) === selectedId);

  if (!open) return null;

  return (
    <div
      className="print-template-modal-overlay"
      role="dialog"
      aria-modal="true"
      aria-labelledby="print-template-title"
      style={{
        position: "fixed",
        inset: 0,
        background: "rgba(0,0,0,0.45)",
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        zIndex: 1000,
      }}
    >
      <div
        style={{
          background: "#fff",
          borderRadius: 8,
          minWidth: 420,
          maxWidth: "90vw",
          boxShadow: "0 8px 32px rgba(0,0,0,0.12)",
        }}
      >
        <header
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            padding: "16px 20px",
            borderBottom: "1px solid #eee",
          }}
        >
          <h2 id="print-template-title" style={{ margin: 0, fontSize: 18 }}>
            Print quotation — choose template
          </h2>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close"
            style={{
              border: "none",
              background: "transparent",
              cursor: "pointer",
              fontSize: 14,
            }}
          >
            Close
          </button>
        </header>

        <div style={{ padding: "16px 20px" }}>
          <p style={{ margin: "0 0 16px", color: "#444" }}>
            Select which HTML/CSS template to use for this quotation.
          </p>

          <label
            htmlFor="quotation-template-select"
            style={{ display: "block", fontWeight: 600, marginBottom: 8 }}
          >
            Template
          </label>

          {loading && <p style={{ margin: 0 }}>Loading templates…</p>}
          {error && (
            <p style={{ margin: "0 0 8px", color: "#c00" }} role="alert">
              {error}
            </p>
          )}

          {!loading && !error && templates.length === 0 && (
            <p style={{ margin: 0 }}>No quotation templates yet. Add one in the API or admin.</p>
          )}

          {!loading && templates.length > 0 && (
            <select
              id="quotation-template-select"
              name="quotationPrintTemplate"
              value={selectedId}
              onChange={(e) => setSelectedId(e.target.value)}
              aria-label="Quotation print template"
              aria-describedby="print-template-title"
              style={{
                width: "100%",
                minHeight: 44,
                padding: "10px 12px",
                fontSize: 15,
                borderRadius: 6,
                border: "1px solid #ccc",
                background: "#fff",
                cursor: "pointer",
              }}
            >
              {templates.map((t) => (
                <option key={t.id} value={String(t.id)}>
                  {t.name}
                  {t.is_default ? " — Default" : ""}
                </option>
              ))}
            </select>
          )}

          {selected && !loading && (
            <p style={{ margin: "12px 0 0", fontSize: 13, color: "#666" }}>
              {selected.is_default && (
                <span
                  style={{
                    display: "inline-block",
                    marginRight: 8,
                    padding: "2px 8px",
                    borderRadius: 4,
                    background: "#e3f2fd",
                    color: "#1565c0",
                    fontSize: 12,
                  }}
                >
                  Default
                </span>
              )}
              Template id: {selected.id}
            </p>
          )}
        </div>

        <footer
          style={{
            display: "flex",
            justifyContent: "flex-end",
            gap: 12,
            padding: "16px 20px",
            borderTop: "1px solid #eee",
          }}
        >
          <button
            type="button"
            onClick={onClose}
            style={{
              padding: "8px 16px",
              borderRadius: 6,
              border: "1px solid #ccc",
              background: "#fff",
              cursor: "pointer",
            }}
          >
            Cancel
          </button>
          <button
            type="button"
            disabled={!selected || loading}
            onClick={() => selected && onPrint(selected)}
            style={{
              padding: "8px 16px",
              borderRadius: 6,
              border: "none",
              background: "#1976d2",
              color: "#fff",
              cursor: selected && !loading ? "pointer" : "not-allowed",
            }}
          >
            Print
          </button>
        </footer>
      </div>
    </div>
  );
}

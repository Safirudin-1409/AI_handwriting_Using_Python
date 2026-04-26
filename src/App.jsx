import { useState, useRef } from "react";

const API_URL = "http://127.0.0.1:8000/api/grade/direct";

const styles = {
  page: {
    minHeight: "100vh",
    background: "linear-gradient(135deg, #0f1117 0%, #1a1d2e 50%, #0f1117 100%)",
    fontFamily: "'Georgia', 'Times New Roman', serif",
    display: "flex",
    flexDirection: "column",
    alignItems: "center",
    padding: "3rem 1rem",
  },
  header: {
    textAlign: "center",
    marginBottom: "2.5rem",
  },
  titleAccent: {
    display: "inline-block",
    fontSize: "0.7rem",
    letterSpacing: "0.3em",
    textTransform: "uppercase",
    color: "#c9a96e",
    marginBottom: "0.75rem",
    fontFamily: "'Courier New', monospace",
  },
  title: {
    fontSize: "2.4rem",
    fontWeight: "700",
    color: "#f0e8d5",
    margin: "0 0 0.5rem",
    letterSpacing: "-0.02em",
    lineHeight: "1.2",
  },
  subtitle: {
    fontSize: "1rem",
    color: "#8a8a9a",
    margin: 0,
    fontFamily: "'Courier New', monospace",
  },
  card: {
    background: "rgba(255,255,255,0.04)",
    border: "1px solid rgba(201,169,110,0.2)",
    borderRadius: "16px",
    padding: "2rem",
    width: "100%",
    maxWidth: "620px",
    backdropFilter: "blur(12px)",
    marginBottom: "1.5rem",
  },
  label: {
    display: "block",
    fontSize: "0.72rem",
    letterSpacing: "0.15em",
    textTransform: "uppercase",
    color: "#c9a96e",
    marginBottom: "0.5rem",
    fontFamily: "'Courier New', monospace",
  },
  input: {
    width: "100%",
    background: "rgba(255,255,255,0.06)",
    border: "1px solid rgba(201,169,110,0.25)",
    borderRadius: "8px",
    padding: "0.75rem 1rem",
    color: "#f0e8d5",
    fontSize: "0.95rem",
    outline: "none",
    boxSizing: "border-box",
    fontFamily: "inherit",
    transition: "border-color 0.2s",
  },
  uploadZone: (active, hasFile) => ({
    border: `2px dashed ${hasFile ? "#c9a96e" : active ? "rgba(201,169,110,0.7)" : "rgba(201,169,110,0.25)"}`,
    borderRadius: "10px",
    padding: "1.5rem",
    textAlign: "center",
    cursor: "pointer",
    background: active ? "rgba(201,169,110,0.06)" : "rgba(255,255,255,0.02)",
    transition: "all 0.2s",
    minHeight: "100px",
    display: "flex",
    flexDirection: "column",
    alignItems: "center",
    justifyContent: "center",
    gap: "0.4rem",
  }),
  uploadIcon: {
    fontSize: "1.5rem",
    marginBottom: "0.2rem",
  },
  uploadText: {
    color: "#8a8a9a",
    fontSize: "0.82rem",
    fontFamily: "'Courier New', monospace",
  },
  uploadFileName: {
    color: "#c9a96e",
    fontSize: "0.85rem",
    fontFamily: "'Courier New', monospace",
    fontWeight: "600",
    wordBreak: "break-all",
    maxWidth: "180px",
  },
  grid2: {
    display: "grid",
    gridTemplateColumns: "1fr 1fr",
    gap: "1.25rem",
    marginBottom: "1.5rem",
  },
  submitBtn: (loading) => ({
    width: "100%",
    padding: "0.9rem",
    background: loading
      ? "rgba(201,169,110,0.3)"
      : "linear-gradient(135deg, #c9a96e, #e8c98a)",
    border: "none",
    borderRadius: "8px",
    color: loading ? "#8a8a9a" : "#0f1117",
    fontSize: "0.9rem",
    fontWeight: "700",
    letterSpacing: "0.1em",
    textTransform: "uppercase",
    cursor: loading ? "not-allowed" : "pointer",
    fontFamily: "'Courier New', monospace",
    transition: "all 0.2s",
  }),
  errorBox: {
    background: "rgba(226,75,74,0.1)",
    border: "1px solid rgba(226,75,74,0.3)",
    borderRadius: "8px",
    padding: "0.85rem 1rem",
    color: "#f09595",
    fontSize: "0.85rem",
    fontFamily: "'Courier New', monospace",
    marginBottom: "1rem",
  },
  sectionLabel: {
    fontSize: "0.68rem",
    letterSpacing: "0.2em",
    textTransform: "uppercase",
    color: "#c9a96e",
    fontFamily: "'Courier New', monospace",
    marginBottom: "1rem",
    borderBottom: "1px solid rgba(201,169,110,0.2)",
    paddingBottom: "0.5rem",
  },
  metricsGrid: {
    display: "grid",
    gridTemplateColumns: "repeat(4, 1fr)",
    gap: "0.75rem",
    marginBottom: "1.5rem",
  },
  metricCard: (color) => ({
    background: "rgba(255,255,255,0.04)",
    border: `1px solid ${color}30`,
    borderRadius: "10px",
    padding: "1rem",
    textAlign: "center",
  }),
  metricValue: (color) => ({
    fontSize: "1.4rem",
    fontWeight: "700",
    color: color,
    display: "block",
    fontFamily: "'Courier New', monospace",
  }),
  metricLabel: {
    fontSize: "0.65rem",
    letterSpacing: "0.12em",
    textTransform: "uppercase",
    color: "#6a6a7a",
    display: "block",
    marginTop: "0.25rem",
    fontFamily: "'Courier New', monospace",
  },
  questionItem: {
    background: "rgba(255,255,255,0.025)",
    border: "1px solid rgba(201,169,110,0.12)",
    borderRadius: "10px",
    marginBottom: "0.75rem",
    overflow: "hidden",
  },
  questionHeader: (isCorrect, open) => ({
    display: "flex",
    justifyContent: "space-between",
    alignItems: "center",
    padding: "0.85rem 1.1rem",
    cursor: "pointer",
    background: open ? "rgba(255,255,255,0.03)" : "transparent",
    borderBottom: open ? "1px solid rgba(201,169,110,0.12)" : "none",
    transition: "background 0.15s",
  }),
  questionHeaderLeft: {
    display: "flex",
    alignItems: "center",
    gap: "0.75rem",
  },
  qNum: {
    fontSize: "0.7rem",
    letterSpacing: "0.1em",
    color: "#6a6a7a",
    fontFamily: "'Courier New', monospace",
  },
  qStatus: (isCorrect) => ({
    fontSize: "0.7rem",
    letterSpacing: "0.08em",
    color: isCorrect ? "#5dca8a" : "#f09595",
    fontFamily: "'Courier New', monospace",
  }),
  chevron: (open) => ({
    color: "#6a6a7a",
    fontSize: "0.75rem",
    transform: open ? "rotate(90deg)" : "rotate(0deg)",
    transition: "transform 0.2s",
    fontFamily: "'Courier New', monospace",
  }),
  questionBody: {
    padding: "0.9rem 1.1rem",
    display: "grid",
    gridTemplateColumns: "1fr 1fr",
    gap: "0.75rem",
  },
  answerBox: (type) => ({
    background:
      type === "student"
        ? "rgba(255,255,255,0.03)"
        : "rgba(93,202,138,0.05)",
    border: `1px solid ${
      type === "student"
        ? "rgba(255,255,255,0.08)"
        : "rgba(93,202,138,0.2)"
    }`,
    borderRadius: "6px",
    padding: "0.7rem 0.85rem",
  }),
  answerLabel: {
    fontSize: "0.6rem",
    letterSpacing: "0.12em",
    textTransform: "uppercase",
    color: "#6a6a7a",
    display: "block",
    marginBottom: "0.3rem",
    fontFamily: "'Courier New', monospace",
  },
  answerText: {
    fontSize: "0.9rem",
    color: "#d0c8b5",
    fontFamily: "'Courier New', monospace",
  },
  marksTag: {
    fontSize: "0.65rem",
    letterSpacing: "0.08em",
    color: "#c9a96e",
    fontFamily: "'Courier New', monospace",
    marginTop: "0.5rem",
  },
  feedbackBox: {
    gridColumn: "1 / -1",
    background: "rgba(201,169,110,0.05)",
    border: "1px solid rgba(201,169,110,0.15)",
    borderRadius: "6px",
    padding: "0.7rem 0.85rem",
  },
  feedbackText: {
    fontSize: "0.82rem",
    color: "#b0a890",
    fontFamily: "'Courier New', monospace",
    fontStyle: "italic",
  },
  summaryBox: {
    background: "rgba(255,255,255,0.025)",
    border: "1px solid rgba(201,169,110,0.15)",
    borderRadius: "10px",
    padding: "1rem 1.1rem",
    marginBottom: "1.5rem",
  },
  summaryText: {
    fontSize: "0.88rem",
    color: "#c0b89a",
    fontFamily: "'Courier New', monospace",
    lineHeight: "1.6",
    margin: 0,
  },
  spinner: {
    display: "inline-block",
    width: "14px",
    height: "14px",
    border: "2px solid rgba(201,169,110,0.3)",
    borderTop: "2px solid #c9a96e",
    borderRadius: "50%",
    animation: "spin 0.8s linear infinite",
    marginRight: "0.5rem",
    verticalAlign: "middle",
  },
  resetBtn: {
    background: "transparent",
    border: "1px solid rgba(201,169,110,0.3)",
    borderRadius: "8px",
    color: "#c9a96e",
    fontSize: "0.75rem",
    letterSpacing: "0.12em",
    textTransform: "uppercase",
    fontFamily: "'Courier New', monospace",
    padding: "0.5rem 1rem",
    cursor: "pointer",
    marginBottom: "1.5rem",
    transition: "all 0.2s",
  },
};

// ── File Upload Zone ────────────────────────────────────────────────────────

function FileUploadZone({ label, file, onFile, accept }) {
  const inputRef = useRef();
  const [dragging, setDragging] = useState(false);

  const handleDrop = (e) => {
    e.preventDefault();
    setDragging(false);
    const f = e.dataTransfer.files[0];
    if (f) onFile(f);
  };

  return (
    <div>
      <label style={styles.label}>{label}</label>
      <div
        style={styles.uploadZone(dragging, !!file)}
        onClick={() => inputRef.current.click()}
        onDragOver={(e) => { e.preventDefault(); setDragging(true); }}
        onDragLeave={() => setDragging(false)}
        onDrop={handleDrop}
      >
        <span style={styles.uploadIcon}>{file ? "📄" : "📁"}</span>
        {file ? (
          <span style={styles.uploadFileName}>{file.name}</span>
        ) : (
          <>
            <span style={{ ...styles.uploadText, color: "#c9c0a8", fontSize: "0.85rem" }}>
              Drop file or click to browse
            </span>
            <span style={styles.uploadText}>{accept.replace(/\./g, "").toUpperCase().replace(/,/g, " · ")}</span>
          </>
        )}
        <input
          ref={inputRef}
          type="file"
          accept={accept}
          style={{ display: "none" }}
          onChange={(e) => e.target.files[0] && onFile(e.target.files[0])}
        />
      </div>
    </div>
  );
}

// ── Question Accordion ──────────────────────────────────────────────────────

function QuestionAccordion({ item }) {
  const [open, setOpen] = useState(false);
  return (
    <div style={styles.questionItem}>
      <div
        style={styles.questionHeader(item.is_correct, open)}
        onClick={() => setOpen(!open)}
      >
        <div style={styles.questionHeaderLeft}>
          <span style={styles.qNum}>Q{item.question_number}</span>
          <span style={styles.qStatus(item.is_correct)}>
            {item.is_correct ? "✓ correct" : "✗ incorrect"}
          </span>
          <span style={{ ...styles.qNum, color: "#c9a96e" }}>
            {item.marks_awarded}/{item.max_marks} marks
          </span>
        </div>
        <span style={styles.chevron(open)}>▶</span>
      </div>
      {open && (
        <div style={styles.questionBody}>
          <div style={styles.answerBox("student")}>
            <span style={styles.answerLabel}>Student's answer</span>
            <span style={styles.answerText}>{item.student_answer || "—"}</span>
            <div style={styles.marksTag}>awarded: {item.marks_awarded} / {item.max_marks}</div>
          </div>
          <div style={styles.answerBox("correct")}>
            <span style={styles.answerLabel}>Correct answer</span>
            <span style={styles.answerText}>{item.correct_answer || "—"}</span>
          </div>
          {item.feedback && (
            <div style={styles.feedbackBox}>
              <span style={styles.answerLabel}>Feedback</span>
              <span style={styles.feedbackText}>{item.feedback}</span>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

// ── Main App ────────────────────────────────────────────────────────────────

export default function App() {
  const [email, setEmail] = useState("");
  const [answerKey, setAnswerKey] = useState(null);
  const [answerSheet, setAnswerSheet] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState(null);

  const handleSubmit = async () => {
    if (!email || !answerKey || !answerSheet) {
      setError("Please provide your email and both files before submitting.");
      return;
    }
    setError("");
    setLoading(true);
    setResult(null);

    try {
      const formData = new FormData();
      formData.append("email", email);
      formData.append("answer_key", answerKey, answerKey.name);
      formData.append("answer_sheet", answerSheet, answerSheet.name);

      const response = await fetch(API_URL, {
        method: "POST",
        body: formData,
      });

      if (!response.ok) {
        const text = await response.text();
        setError(`Server error ${response.status}: ${text}`);
        return;
      }

      const raw = await response.json();
      const data = Array.isArray(raw) ? raw[0] : raw;
      setResult(data);
    } catch (e) {
      setError(`Connection failed: ${e.message}`);
    } finally {
      setLoading(false);
    }
  };

  const handleReset = () => {
    setResult(null);
    setError("");
    setAnswerKey(null);
    setAnswerSheet(null);
    setEmail("");
  };

  const pct = result ? parseFloat(result.score_percentage) : 0;
  const pctColor = pct >= 75 ? "#5dca8a" : pct >= 50 ? "#c9a96e" : "#f09595";

  return (
    <div style={styles.page}>
      <style>{`
        * { box-sizing: border-box; margin: 0; padding: 0; }
        body { background: #0f1117; }
        @keyframes spin { to { transform: rotate(360deg); } }
        input:focus { border-color: rgba(201,169,110,0.6) !important; box-shadow: 0 0 0 2px rgba(201,169,110,0.1); }
      `}</style>

      {/* Header */}
      <div style={styles.header}>
        <span style={styles.titleAccent}>AI Grading System</span>
        <h1 style={styles.title}>Answer Sheet Grader</h1>
        <p style={styles.subtitle}>Upload key + student sheet → instant analysis</p>
      </div>

      {/* Input Card */}
      {!result && (
        <div style={styles.card}>
          <div style={{ marginBottom: "1.25rem" }}>
            <label style={styles.label}>Student Email</label>
            <input
              type="email"
              placeholder="student@example.com"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              style={styles.input}
            />
          </div>

          <div style={styles.grid2}>
            <FileUploadZone
              label="Answer Key"
              file={answerKey}
              onFile={setAnswerKey}
              accept=".png,.jpg,.jpeg,.pdf"
            />
            <FileUploadZone
              label="Answer Sheet"
              file={answerSheet}
              onFile={setAnswerSheet}
              accept=".png,.jpg,.jpeg,.pdf"
            />
          </div>

          {error && <div style={styles.errorBox}>{error}</div>}

          <button
            style={styles.submitBtn(loading)}
            onClick={handleSubmit}
            disabled={loading}
          >
            {loading && <span style={styles.spinner} />}
            {loading ? "Analyzing..." : "Submit for Grading"}
          </button>
        </div>
      )}

      {/* Results Card */}
      {result && (
        <>
          <button style={styles.resetBtn} onClick={handleReset}>
            ← Grade Another Sheet
          </button>

          <div style={styles.card}>
            <div style={styles.sectionLabel}>Results Summary</div>

            <div style={styles.metricsGrid}>
              {[
                { label: "Score", value: `${result.marks_scored}/${result.total_marks}`, color: "#c9a96e" },
                { label: "Percentage", value: `${result.score_percentage}%`, color: pctColor },
                { label: "Correct", value: result.correct, color: "#5dca8a" },
                { label: "Wrong", value: result.wrong, color: "#f09595" },
              ].map((m) => (
                <div key={m.label} style={styles.metricCard(m.color)}>
                  <span style={styles.metricValue(m.color)}>{m.value}</span>
                  <span style={styles.metricLabel}>{m.label}</span>
                </div>
              ))}
            </div>

            {result.performance_summary && (
              <>
                <div style={styles.sectionLabel}>Performance Summary</div>
                <div style={styles.summaryBox}>
                  <p style={styles.summaryText}>{result.performance_summary}</p>
                </div>
              </>
            )}

            <div style={styles.sectionLabel}>Question Breakdown</div>
            {result.results?.map((item) => (
              <QuestionAccordion key={item.question_number} item={item} />
            ))}
          </div>
        </>
      )}
    </div>
  );
}

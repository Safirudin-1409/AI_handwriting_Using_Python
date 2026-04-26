import { useState, useEffect, useRef } from 'react'
import axios from 'axios'

const API_BASE = 'http://127.0.0.1:8000'

export default function UploadForm({ onStart, onSuccess, onError, onStepChange }) {
  const [email, setEmail] = useState('')
  const [answerKeys, setAnswerKeys] = useState([])
  const [selectedKey, setSelectedKey] = useState('')
  const [file, setFile] = useState(null)
  const [preview, setPreview] = useState(null)
  const [dragOver, setDragOver] = useState(false)
  const [isSubmitting, setIsSubmitting] = useState(false)
  const fileInputRef = useRef(null)

  // ── PDF Answer Key Upload state ──────────────────────────────────────────
  const [pdfFile, setPdfFile] = useState(null)
  const [pdfTitle, setPdfTitle] = useState('')
  const [pdfSubject, setPdfSubject] = useState('')
  const [isUploadingPdf, setIsUploadingPdf] = useState(false)
  const [pdfUploadMsg, setPdfUploadMsg] = useState(null)   // { type: 'success'|'error', text }
  const pdfInputRef = useRef(null)

  // Fetch answer keys on mount
  const fetchAnswerKeys = () => {
    axios.get(`${API_BASE}/api/answer-keys/`)
      .then(res => {
        setAnswerKeys(res.data)
        if (res.data.length > 0 && !selectedKey) {
          setSelectedKey(res.data[0].id)
        }
      })
      .catch(() => {})
  }

  useEffect(() => {
    fetchAnswerKeys()
  }, [])

  // Image preview for answer sheet
  useEffect(() => {
    if (!file) { setPreview(null); return }
    const url = URL.createObjectURL(file)
    setPreview(url)
    return () => URL.revokeObjectURL(url)
  }, [file])

  const handleFileChange = (e) => {
    const selected = e.target.files?.[0]
    if (selected) setFile(selected)
  }

  const handleDrop = (e) => {
    e.preventDefault()
    setDragOver(false)
    const dropped = e.dataTransfer.files?.[0]
    if (dropped) setFile(dropped)
  }

  const handleDragOver = (e) => { e.preventDefault(); setDragOver(true) }
  const handleDragLeave = () => setDragOver(false)

  // ── Upload PDF answer key ─────────────────────────────────────────────────
  const handlePdfUpload = async () => {
    if (!pdfFile || !pdfTitle.trim()) return
    setIsUploadingPdf(true)
    setPdfUploadMsg(null)

    const formData = new FormData()
    formData.append('file', pdfFile)
    formData.append('title', pdfTitle.trim())
    formData.append('subject', pdfSubject.trim())

    try {
      const res = await axios.post(`${API_BASE}/api/answer-keys/upload-pdf`, formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
        timeout: 60000,
      })
      const newKey = res.data
      setPdfUploadMsg({ type: 'success', text: `✅ Answer key "${newKey.title}" uploaded successfully!` })
      setPdfFile(null)
      setPdfTitle('')
      setPdfSubject('')
      // Refresh list and auto-select the new key
      const updated = await axios.get(`${API_BASE}/api/answer-keys/`)
      setAnswerKeys(updated.data)
      setSelectedKey(newKey.id)
    } catch (err) {
      const detail = err.response?.data?.detail || err.message || 'Upload failed'
      setPdfUploadMsg({ type: 'error', text: `❌ ${detail}` })
    } finally {
      setIsUploadingPdf(false)
    }
  }

  const canSubmit = email.trim() && selectedKey && file && !isSubmitting

  const handleSubmit = async (e) => {
    e.preventDefault()
    if (!canSubmit) return

    setIsSubmitting(true)
    onStart()

    try {
      onStepChange(1)

      const formData = new FormData()
      formData.append('file', file)
      formData.append('answer_key_id', selectedKey)
      formData.append('email', email.trim())

      onStepChange(2)

      const response = await axios.post(`${API_BASE}/api/grade/`, formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
        timeout: 120000,
      })

      onStepChange(3)
      setTimeout(() => { onSuccess(response.data) }, 800)

    } catch (err) {
      const msg = err.response?.data?.detail || err.message || 'Something went wrong'
      onError(msg)
    } finally {
      setIsSubmitting(false)
    }
  }

  return (
    <form onSubmit={handleSubmit}>
      <div className="form-grid">
        {/* Left Column */}
        <div className="card">
          <div className="card-title">
            <span className="icon">📧</span>
            Student Details &amp; Answer Key
          </div>

          <div className="form-group">
            <label className="form-label" htmlFor="email-input">Student Email *</label>
            <input
              id="email-input"
              className="form-input"
              type="email"
              placeholder="student@example.com"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
            />
          </div>

          {/* ── PDF Answer Key Upload ─────────────────────────────── */}
          <div className="form-group">
            <label className="form-label">Upload Answer Key PDF</label>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
              <input
                className="form-input"
                type="text"
                placeholder="Exam title *"
                value={pdfTitle}
                onChange={(e) => setPdfTitle(e.target.value)}
              />
              <input
                className="form-input"
                type="text"
                placeholder="Subject (optional)"
                value={pdfSubject}
                onChange={(e) => setPdfSubject(e.target.value)}
              />
              <div style={{ display: 'flex', gap: '8px', alignItems: 'center' }}>
                <button
                  type="button"
                  className="btn"
                  style={{
                    flex: '0 0 auto',
                    padding: '8px 14px',
                    fontSize: '0.82rem',
                    background: 'var(--bg-card)',
                    border: '1px dashed var(--border)',
                    borderRadius: '8px',
                    cursor: 'pointer',
                    color: 'var(--text-muted)',
                    whiteSpace: 'nowrap',
                  }}
                  onClick={() => pdfInputRef.current?.click()}
                >
                  📎 {pdfFile ? pdfFile.name : 'Choose PDF'}
                </button>
                <input
                  ref={pdfInputRef}
                  type="file"
                  accept=".pdf"
                  style={{ display: 'none' }}
                  onChange={(e) => {
                    const f = e.target.files?.[0]
                    if (f) { setPdfFile(f); setPdfUploadMsg(null) }
                  }}
                />
                <button
                  type="button"
                  className="btn btn-primary"
                  style={{ flex: '0 0 auto', padding: '8px 16px', fontSize: '0.82rem' }}
                  disabled={!pdfFile || !pdfTitle.trim() || isUploadingPdf}
                  onClick={handlePdfUpload}
                >
                  {isUploadingPdf ? (
                    <><span className="spinner" style={{ width: '12px', height: '12px' }} /> Uploading…</>
                  ) : 'Upload'}
                </button>
              </div>
              {pdfUploadMsg && (
                <div style={{
                  fontSize: '0.8rem',
                  padding: '6px 10px',
                  borderRadius: '6px',
                  background: pdfUploadMsg.type === 'success' ? 'rgba(34,197,94,0.12)' : 'rgba(239,68,68,0.12)',
                  color: pdfUploadMsg.type === 'success' ? '#22c55e' : '#ef4444',
                  border: `1px solid ${pdfUploadMsg.type === 'success' ? 'rgba(34,197,94,0.3)' : 'rgba(239,68,68,0.3)'}`,
                }}>
                  {pdfUploadMsg.text}
                </div>
              )}
            </div>
          </div>

          {/* ── Answer Key selector ──────────────────────────────── */}
          <div className="form-group">
            <label className="form-label" htmlFor="answer-key-select">Select Answer Key *</label>
            {answerKeys.length > 0 ? (
              <select
                id="answer-key-select"
                className="form-select"
                value={selectedKey}
                onChange={(e) => setSelectedKey(e.target.value)}
              >
                {answerKeys.map(key => (
                  <option key={key.id} value={key.id}>
                    {key.title}{key.subject ? ` — ${key.subject}` : ''}{key.question_count > 0 ? ` (${key.question_count} Q)` : ''}
                  </option>
                ))}
              </select>
            ) : (
              <div className="form-input" style={{ color: 'var(--text-muted)' }}>
                Upload a PDF answer key above to get started.
              </div>
            )}
          </div>
        </div>

        {/* Right Column */}
        <div className="card">
          <div className="card-title">
            <span className="icon">📄</span>
            Answer Sheet Upload
          </div>

          <div
            className={`upload-zone ${dragOver ? 'drag-over' : ''} ${file ? 'has-file' : ''}`}
            onDrop={handleDrop}
            onDragOver={handleDragOver}
            onDragLeave={handleDragLeave}
            onClick={() => fileInputRef.current?.click()}
          >
            <input
              ref={fileInputRef}
              type="file"
              accept=".png,.jpg,.jpeg,.bmp,.tiff,.webp"
              onChange={handleFileChange}
            />
            <div className="upload-icon">
              {file ? '✅' : '📷'}
            </div>
            <div className="upload-text">
              {file ? (
                <>File selected</>
              ) : (
                <>
                  <strong>Click to upload</strong> or drag &amp; drop<br />
                  PNG, JPG, JPEG, BMP, TIFF, WEBP
                </>
              )}
            </div>
            {file && (
              <div className="upload-filename">
                {file.name}
              </div>
            )}
          </div>

          {preview && (
            <div className="image-preview">
              <img src={preview} alt="Answer sheet preview" />
            </div>
          )}
        </div>
      </div>

      <button
        type="submit"
        className="btn btn-primary btn-full"
        disabled={!canSubmit}
      >
        {isSubmitting ? (
          <>
            <span className="spinner" />
            Processing...
          </>
        ) : (
          <>🚀 Grade Answer Sheet</>
        )}
      </button>
    </form>
  )
}

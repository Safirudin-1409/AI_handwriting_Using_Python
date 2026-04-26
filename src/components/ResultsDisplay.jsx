export default function ResultsDisplay({ result, onReset }) {
  const {
    marks_scored,
    total_marks,
    score_percentage,
    total_questions_attempted,
    mcq_questions,
    paragraph_questions,
    correct,
    wrong,
    performance_summary,
    results,
    student_email,
  } = result

  return (
    <div className="results">
      {/* Back Button */}
      <button className="btn btn-back" onClick={onReset}>
        ← Grade Another Sheet
      </button>

      {/* Email Status */}
      {student_email && (
        <div className="email-status sent">
          ✉️ Results sent to <strong>&nbsp;{student_email}</strong>
        </div>
      )}

      {/* Score Banner */}
      <div className="score-banner">
        <div className="score-number">
          {Math.round(marks_scored)}
          <span>/{Math.round(total_marks)}</span>
        </div>
        <div className="score-percentage">{Math.round(score_percentage)}%</div>
        <div className="score-label">Final Score</div>
      </div>

      {/* Stats Row */}
      <div className="stats-row">
        <div className="stat-card">
          <div className="stat-value purple">{total_questions_attempted}</div>
          <div className="stat-label">Attempted</div>
        </div>
        <div className="stat-card">
          <div className="stat-value green">{correct}</div>
          <div className="stat-label">Correct</div>
        </div>
        <div className="stat-card">
          <div className="stat-value red">{wrong}</div>
          <div className="stat-label">Wrong</div>
        </div>
        <div className="stat-card">
          <div className="stat-value blue">
            {mcq_questions} / {paragraph_questions}
          </div>
          <div className="stat-label">MCQ / Para</div>
        </div>
      </div>

      {/* Performance Summary */}
      {performance_summary && (
        <div className="summary-card">
          <div className="card-title">
            <span className="icon">📊</span>
            Performance Summary
          </div>
          <p>{performance_summary}</p>
        </div>
      )}

      {/* Per-Question Breakdown */}
      <div className="questions-section">
        <div className="questions-title">📝 Question-by-Question Breakdown</div>

        {results.map((q, idx) => {
          const status = q.is_correct ? 'correct'
            : q.marks_awarded > 0 ? 'partial'
            : 'wrong'

          const statusIcon = q.is_correct ? '✅'
            : q.marks_awarded > 0 ? '🔶'
            : '❌'

          return (
            <div key={idx} className={`question-card ${status}`}>
              <div className="question-header">
                <div className="question-number">
                  <span className="question-status">{statusIcon}</span>
                  <span className="question-num-badge">Q{q.question_number}</span>
                  <span className="question-type">{q.type}</span>
                </div>
                <span className={`question-marks ${status}`}>
                  {q.marks_awarded}/{q.max_marks}
                </span>
              </div>

              <div className="question-body">
                <div className="answer-block">
                  <div className="answer-label">Correct Answer</div>
                  <div className="answer-text">{q.correct_answer}</div>
                </div>
                <div className="answer-block">
                  <div className="answer-label">Student Answer</div>
                  <div className="answer-text">
                    {q.student_answer || <em style={{ color: 'var(--text-muted)' }}>Not answered</em>}
                  </div>
                </div>
              </div>

              {q.feedback && (
                <div className="question-feedback">
                  {q.feedback}
                </div>
              )}
            </div>
          )
        })}
      </div>
    </div>
  )
}

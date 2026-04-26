const STEPS = [
  { icon: '📤', label: 'Uploading answer sheet...' },
  { icon: '🔍', label: 'Extracting text with Mistral AI...' },
  { icon: '🤖', label: 'Grading with Groq AI...' },
  { icon: '✅', label: 'Finalizing results...' },
]

export default function LoadingState({ step }) {
  return (
    <div className="card">
      <div className="loading-overlay">
        <div className="loading-spinner-lg" />
        <div>
          <div className="loading-text" style={{ fontWeight: 600, fontSize: '1rem', marginBottom: '0.5rem' }}>
            Processing Your Answer Sheet
          </div>
          <div className="loading-text">
            This may take 15-30 seconds...
          </div>
        </div>

        <div className="loading-steps">
          {STEPS.map((s, i) => {
            const stepNum = i + 1
            let cls = 'loading-step'
            if (stepNum < step) cls += ' done'
            else if (stepNum === step) cls += ' active'

            return (
              <div key={i} className={cls}>
                <span>{stepNum < step ? '✓' : s.icon}</span>
                <span>{s.label}</span>
              </div>
            )
          })}
        </div>
      </div>
    </div>
  )
}

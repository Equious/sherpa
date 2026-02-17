import { useState } from 'react';
import { motion } from 'framer-motion';
import './InitializeScreen.css';

interface InitializeScreenProps {
  onInitialize: (configPath: string, datasetPath: string) => void;
  isLoading: boolean;
  error: string | null;
}

export function InitializeScreen({ onInitialize, isLoading, error }: InitializeScreenProps) {
  const [useTestData, setUseTestData] = useState(true);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();

    if (useTestData) {
      onInitialize('../configs/test.json', '../data/test-sample.csv');
    } else {
      onInitialize('../configs/ambassador.json', '../data/ambassador-applications.csv');
    }
  };

  return (
    <div className="initialize-screen">
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.6 }}
        className="initialize-card"
      >
        <div className="initialize-header">
          <h1 className="text-gradient">Conversational Filter</h1>
          <p className="initialize-subtitle">
            AI-powered conversational data filtering for any dataset
          </p>
        </div>

        <form onSubmit={handleSubmit} className="initialize-form">
          <div className="dataset-selector">
            <label className="dataset-option">
              <input
                type="radio"
                name="dataset"
                checked={useTestData}
                onChange={() => setUseTestData(true)}
              />
              <div className="dataset-option-content">
                <div className="dataset-option-header">
                  <span className="dataset-option-title">Test Dataset</span>
                  <span className="badge badge-green">Recommended</span>
                </div>
                <p className="dataset-option-description">
                  50 applications • Instant scoring • Perfect for testing
                </p>
              </div>
            </label>

            <label className="dataset-option">
              <input
                type="radio"
                name="dataset"
                checked={!useTestData}
                onChange={() => setUseTestData(false)}
              />
              <div className="dataset-option-content">
                <div className="dataset-option-header">
                  <span className="dataset-option-title">Full Dataset</span>
                  <span className="badge badge-amber">Production</span>
                </div>
                <p className="dataset-option-description">
                  2,041 applications • ~2 min first run • $5-8 API cost
                </p>
              </div>
            </label>
          </div>

          {error && (
            <motion.div
              initial={{ opacity: 0, height: 0 }}
              animate={{ opacity: 1, height: 'auto' }}
              className="error-message"
            >
              <svg width="20" height="20" viewBox="0 0 20 20" fill="none">
                <circle cx="10" cy="10" r="8" stroke="currentColor" strokeWidth="2" />
                <path d="M10 6v4M10 14h.01" stroke="currentColor" strokeWidth="2" strokeLinecap="round" />
              </svg>
              {error}
            </motion.div>
          )}

          <button
            type="submit"
            className="initialize-button"
            disabled={isLoading}
          >
            {isLoading ? (
              <>
                <div className="button-spinner" />
                Initializing...
              </>
            ) : (
              <>
                <svg width="20" height="20" viewBox="0 0 20 20" fill="none">
                  <path
                    d="M10 3v14M17 10H3"
                    stroke="currentColor"
                    strokeWidth="2"
                    strokeLinecap="round"
                  />
                </svg>
                Start Filtering
              </>
            )}
          </button>
        </form>

        <div className="initialize-features">
          <div className="feature-item">
            <svg width="24" height="24" viewBox="0 0 24 24" fill="none">
              <path d="M12 2L2 7l10 5 10-5-10-5z" stroke="var(--accent-blue)" strokeWidth="2" strokeLinejoin="round"/>
              <path d="M2 17l10 5 10-5M2 12l10 5 10-5" stroke="var(--accent-blue)" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
            </svg>
            <div>
              <div className="feature-title">AI-Guided Filtering</div>
              <div className="feature-description">Conversational interface that asks strategic questions</div>
            </div>
          </div>
          <div className="feature-item">
            <svg width="24" height="24" viewBox="0 0 24 24" fill="none">
              <path d="M9 11l3 3L22 4" stroke="var(--accent-green)" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
              <path d="M21 12v7a2 2 0 01-2 2H5a2 2 0 01-2-2V5a2 2 0 012-2h11" stroke="var(--accent-green)" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
            </svg>
            <div>
              <div className="feature-title">Transparent Reasoning</div>
              <div className="feature-description">See exactly why each filter is applied</div>
            </div>
          </div>
          <div className="feature-item">
            <svg width="24" height="24" viewBox="0 0 24 24" fill="none">
              <rect x="3" y="3" width="7" height="7" stroke="var(--accent-amber)" strokeWidth="2" rx="1"/>
              <rect x="14" y="3" width="7" height="7" stroke="var(--accent-amber)" strokeWidth="2" rx="1"/>
              <rect x="14" y="14" width="7" height="7" stroke="var(--accent-amber)" strokeWidth="2" rx="1"/>
              <rect x="3" y="14" width="7" height="7" stroke="var(--accent-amber)" strokeWidth="2" rx="1"/>
            </svg>
            <div>
              <div className="feature-title">Real-Time Analytics</div>
              <div className="feature-description">Live stats and data visualization</div>
            </div>
          </div>
        </div>
      </motion.div>
    </div>
  );
}

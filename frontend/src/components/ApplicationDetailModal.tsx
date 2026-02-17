import React, { useState, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import './ApplicationDetailModal.css';

interface ApplicationDetail {
  id: string;
  email: string | null;
  discord: string | null;
  weighted_score: number;
  total_score: number;
  scores: { [key: string]: number };
  fields: { [key: string]: string };
}

interface ApplicationDetailModalProps {
  isOpen: boolean;
  onClose: () => void;
  applicationId: string;
  conversationId: string;
  isSelected: boolean;
  onToggleSelect: (id: string) => void;
}

export default function ApplicationDetailModal({
  isOpen,
  onClose,
  applicationId,
  conversationId,
  isSelected,
  onToggleSelect
}: ApplicationDetailModalProps) {
  const [application, setApplication] = useState<ApplicationDetail | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (isOpen && applicationId) {
      fetchApplication();
    }
  }, [isOpen, applicationId]);

  const fetchApplication = async () => {
    setLoading(true);
    setError(null);

    try {
      const response = await fetch('http://localhost:8000/api/v2/get-applications', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          conversation_id: conversationId,
          application_ids: [applicationId]
        })
      });

      if (!response.ok) {
        throw new Error('Failed to fetch application');
      }

      const data = await response.json();
      if (data.applications && data.applications.length > 0) {
        setApplication(data.applications[0]);
      } else {
        throw new Error('Application not found');
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unknown error');
    } finally {
      setLoading(false);
    }
  };

  if (!isOpen) return null;

  return (
    <AnimatePresence>
      <motion.div
        className="modal-overlay"
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        exit={{ opacity: 0 }}
        onClick={onClose}
      >
        <motion.div
          className="modal-content application-detail-modal"
          initial={{ scale: 0.9, opacity: 0 }}
          animate={{ scale: 1, opacity: 1 }}
          exit={{ scale: 0.9, opacity: 0 }}
          onClick={(e) => e.stopPropagation()}
        >
          <div className="modal-header">
            <h2>Application Details</h2>
            <div className="modal-header-actions">
              <button
                className={`star-button ${isSelected ? 'selected' : ''}`}
                onClick={() => onToggleSelect(applicationId)}
                title={isSelected ? 'Unselect candidate' : 'Select candidate'}
              >
                <svg width="24" height="24" viewBox="0 0 24 24" fill={isSelected ? 'currentColor' : 'none'}>
                  <path
                    d="M12 2L15.09 8.26L22 9.27L17 14.14L18.18 21.02L12 17.77L5.82 21.02L7 14.14L2 9.27L8.91 8.26L12 2Z"
                    stroke="currentColor"
                    strokeWidth="2"
                    strokeLinecap="round"
                    strokeLinejoin="round"
                  />
                </svg>
              </button>
              <button className="modal-close" onClick={onClose}>×</button>
            </div>
          </div>

          <div className="modal-body">
            {loading && (
              <div className="modal-loading">
                <div className="loading-spinner"></div>
                <p>Loading application...</p>
              </div>
            )}

            {error && (
              <div className="modal-error">
                <p>Error: {error}</p>
                <button onClick={fetchApplication}>Retry</button>
              </div>
            )}

            {!loading && !error && application && (
              <div className="application-detail-content">
                <div className="detail-identity">
                  {application.email && <div className="identity-item-large">{application.email}</div>}
                  {application.discord && <div className="identity-item-large discord">{application.discord}</div>}
                  <div className="detail-id">ID: {application.id}</div>
                </div>

                <div className="detail-scores">
                  <div className="detail-score-card primary">
                    <div className="score-label">Weighted Score</div>
                    <div className="score-value-large">{application.weighted_score.toFixed(3)}</div>
                  </div>
                  <div className="detail-score-card">
                    <div className="score-label">Total Score</div>
                    <div className="score-value-large">{application.total_score.toFixed(3)}</div>
                  </div>
                </div>

                <div className="detail-section">
                  <h3>Criterion Scores</h3>
                  <div className="criterion-scores-grid">
                    {Object.entries(application.scores).map(([criterion, score]) => (
                      <div key={criterion} className="criterion-score-item">
                        <span className="criterion-name">{criterion.replace(/_/g, ' ')}</span>
                        <span className="criterion-value">{score.toFixed(2)}</span>
                      </div>
                    ))}
                  </div>
                </div>

                <div className="detail-section">
                  <h3>Application Responses</h3>
                  <div className="response-fields">
                    {Object.entries(application.fields)
                      .filter(([key, value]) => value && value.trim() !== '')
                      .map(([key, value]) => (
                        <div key={key} className="response-field">
                          <div className="response-field-label">{key}</div>
                          <div className="response-field-value">{value}</div>
                        </div>
                      ))}
                  </div>
                </div>
              </div>
            )}
          </div>

          <div className="modal-footer">
            <button className="btn-secondary" onClick={onClose}>
              Close
            </button>
          </div>
        </motion.div>
      </motion.div>
    </AnimatePresence>
  );
}

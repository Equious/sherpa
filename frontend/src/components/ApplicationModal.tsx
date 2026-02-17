import React, { useState, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import './ApplicationModal.css';

interface Application {
  id: string;
  email: string | null;
  discord: string | null;
  weighted_score: number;
  total_score: number;
  scores: { [key: string]: number };
  fields: { [key: string]: string };
}

interface ApplicationModalProps {
  isOpen: boolean;
  onClose: () => void;
  applicationIds: string[];
  conversationId: string;
  onSendMessage: (message: string) => Promise<void>;
}

export default function ApplicationModal({
  isOpen,
  onClose,
  applicationIds,
  conversationId,
  onSendMessage
}: ApplicationModalProps) {
  const [applications, setApplications] = useState<Application[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [expandedId, setExpandedId] = useState<string | null>(null);

  useEffect(() => {
    if (isOpen && applicationIds.length > 0) {
      fetchApplications();
    }
  }, [isOpen, applicationIds]);

  const fetchApplications = async () => {
    setLoading(true);
    setError(null);

    console.log('=== FRONTEND DEBUG ===');
    console.log('Requesting applications:', applicationIds.length);
    console.log('First 5 IDs:', applicationIds.slice(0, 5));

    try {
      const response = await fetch('http://localhost:8000/api/v2/get-applications', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          conversation_id: conversationId,
          application_ids: applicationIds
        })
      });

      if (!response.ok) {
        throw new Error('Failed to fetch applications');
      }

      const data = await response.json();
      console.log('Received applications:', data.applications.length);
      console.log('Score range:',
        Math.min(...data.applications.map((a: Application) => a.weighted_score)).toFixed(3),
        '-',
        Math.max(...data.applications.map((a: Application) => a.weighted_score)).toFixed(3)
      );
      console.log('=== END DEBUG ===');
      setApplications(data.applications);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unknown error');
    } finally {
      setLoading(false);
    }
  };

  const toggleExpand = (id: string) => {
    setExpandedId(expandedId === id ? null : id);
  };

  const handleKeepApplication = (id: string) => {
    // Remove from the list (user wants to keep it)
    setApplications(prev => prev.filter(app => app.id !== id));
  };

  const handleConfirmRemoval = async () => {
    // Update the pending removal list on the backend
    const idsToRemove = applications.map(app => app.id);

    try {
      // Update pending removal list
      await fetch('http://localhost:8000/api/v2/update-pending-removal', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          conversation_id: conversationId,
          application_ids: idsToRemove
        })
      });

      // Close modal first
      onClose();

      // Send confirmation message through chat (this will update UI)
      const count = idsToRemove.length;
      await onSendMessage(`Please proceed with removing the ${count} application${count !== 1 ? 's' : ''} I've reviewed and curated for removal.`);
    } catch (err) {
      console.error('Failed to confirm removal:', err);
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
          className="modal-content"
          initial={{ scale: 0.9, opacity: 0 }}
          animate={{ scale: 1, opacity: 1 }}
          exit={{ scale: 0.9, opacity: 0 }}
          onClick={(e) => e.stopPropagation()}
        >
          <div className="modal-header">
            <h2>Review Applications</h2>
            <button className="modal-close" onClick={onClose}>×</button>
          </div>

          <div className="modal-body">
            {loading && (
              <div className="modal-loading">
                <div className="loading-spinner"></div>
                <p>Loading applications...</p>
              </div>
            )}

            {error && (
              <div className="modal-error">
                <p>Error: {error}</p>
                <button onClick={fetchApplications}>Retry</button>
              </div>
            )}

            {!loading && !error && applications.length === 0 && (
              <p className="modal-empty">No applications found</p>
            )}

            {!loading && !error && applications.length > 0 && (
              <div className="applications-list">
                <div className="applications-count">
                  Showing {applications.length} application{applications.length !== 1 ? 's' : ''}
                </div>

                {applications.map((app, index) => (
                  <motion.div
                    key={app.id}
                    className="application-card"
                    initial={{ opacity: 0, y: 20 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ delay: index * 0.05 }}
                  >
                    <div className="application-card-header">
                      <button
                        className="keep-button"
                        onClick={(e) => {
                          e.stopPropagation();
                          handleKeepApplication(app.id);
                        }}
                        title="Keep this application (remove from removal list)"
                      >
                        <svg width="20" height="20" viewBox="0 0 24 24" fill="none">
                          <path
                            d="M3 6h18M8 6V4a1 1 0 011-1h6a1 1 0 011 1v2m2 0v14a2 2 0 01-2 2H8a2 2 0 01-2-2V6h12z"
                            stroke="currentColor"
                            strokeWidth="2"
                            strokeLinecap="round"
                            strokeLinejoin="round"
                          />
                        </svg>
                      </button>
                    </div>

                    <div
                      className="application-summary"
                      onClick={() => toggleExpand(app.id)}
                    >
                      <div className="application-header">
                        <div className="application-identity">
                          <div className="application-name">
                            {app.email && <span className="identity-item">{app.email}</span>}
                            {app.discord && <span className="identity-item">{app.discord}</span>}
                            {!app.email && !app.discord && <span className="identity-item">No contact info</span>}
                          </div>
                          <span className="application-id-small">ID: {app.id}</span>
                        </div>
                        <span className="application-score">
                          Score: {app.weighted_score.toFixed(3)}
                        </span>
                      </div>

                      <div className="application-scores">
                        {Object.entries(app.scores).map(([criterion, score]) => (
                          <div key={criterion} className="criterion-badge">
                            <span className="criterion-name">{criterion}</span>
                            <span className="criterion-score">{score.toFixed(2)}</span>
                          </div>
                        ))}
                      </div>

                      <div className="expand-indicator">
                        {expandedId === app.id ? '▼' : '▶'}
                        {expandedId === app.id ? ' Hide' : ' Show'} Details
                      </div>
                    </div>

                    <AnimatePresence>
                      {expandedId === app.id && (
                        <motion.div
                          className="application-details"
                          initial={{ height: 0, opacity: 0 }}
                          animate={{ height: 'auto', opacity: 1 }}
                          exit={{ height: 0, opacity: 0 }}
                        >
                          <div className="details-content">
                            {Object.entries(app.fields)
                              .filter(([key, value]) => value && value.trim() !== '')
                              .map(([key, value]) => (
                                <div key={key} className="field-row">
                                  <div className="field-label">{key}</div>
                                  <div className="field-value">{value}</div>
                                </div>
                              ))}
                          </div>
                        </motion.div>
                      )}
                    </AnimatePresence>
                  </motion.div>
                ))}
              </div>
            )}
          </div>

          <div className="modal-footer">
            <div className="modal-footer-info">
              {applications.length > 0 && (
                <span className="removal-count">
                  {applications.length} application{applications.length !== 1 ? 's' : ''} marked for removal
                </span>
              )}
              {applications.length === 0 && (
                <span className="removal-count">
                  All applications removed from list - none will be deleted
                </span>
              )}
            </div>
            <div className="modal-footer-actions">
              <button className="btn-secondary" onClick={onClose}>
                Cancel
              </button>
              <button
                className="btn-danger"
                onClick={handleConfirmRemoval}
                disabled={applications.length === 0}
              >
                Confirm Removal
              </button>
            </div>
          </div>
        </motion.div>
      </motion.div>
    </AnimatePresence>
  );
}

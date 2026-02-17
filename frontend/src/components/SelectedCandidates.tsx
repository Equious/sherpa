import { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import './SelectedCandidates.css';

interface SelectedCandidate {
  id: string;
  email?: string;
  discord?: string;
  score: number;
}

interface SelectedCandidatesProps {
  selectedIds: Set<string>;
  conversationId: string;
  onViewCandidate: (id: string) => void;
  onRemoveCandidate: (id: string) => void;
}

export function SelectedCandidates({
  selectedIds,
  conversationId,
  onViewCandidate,
  onRemoveCandidate
}: SelectedCandidatesProps) {
  const [candidates, setCandidates] = useState<SelectedCandidate[]>([]);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (selectedIds.size > 0) {
      fetchCandidates();
    } else {
      setCandidates([]);
    }
  }, [selectedIds]);

  const fetchCandidates = async () => {
    setLoading(true);
    try {
      const response = await fetch('http://localhost:8000/api/v2/get-applications', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          conversation_id: conversationId,
          application_ids: Array.from(selectedIds)
        })
      });

      if (response.ok) {
        const data = await response.json();
        setCandidates(data.applications.map((app: any) => ({
          id: app.id,
          email: app.email,
          discord: app.discord,
          score: app.weighted_score
        })));
      }
    } catch (err) {
      console.error('Failed to fetch selected candidates:', err);
    } finally {
      setLoading(false);
    }
  };

  if (selectedIds.size === 0) {
    return (
      <div className="selected-candidates-empty">
        <div className="empty-icon">⭐</div>
        <h3>No Candidates Selected</h3>
        <p>Click the star icon on candidates to add them to your selection.</p>
      </div>
    );
  }

  if (loading) {
    return (
      <div className="selected-candidates-empty">
        <div className="loading-spinner"></div>
        <p>Loading selected candidates...</p>
      </div>
    );
  }

  return (
    <div className="selected-candidates">
      <div className="selected-header">
        <h3>Selected Candidates</h3>
        <div className="badge badge-amber mono">
          {selectedIds.size} selected
        </div>
      </div>

      <div className="selected-list">
        {candidates.map((candidate, index) => (
          <motion.div
            key={candidate.id}
            initial={{ opacity: 0, x: -20 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ delay: index * 0.05 }}
            className="selected-candidate-card"
          >
            <div
              className="selected-candidate-info"
              onClick={() => onViewCandidate(candidate.id)}
            >
              <div className="selected-rank">#{index + 1}</div>
              <div className="selected-identity">
                {candidate.email && <div className="selected-email">{candidate.email}</div>}
                {candidate.discord && <div className="selected-discord">{candidate.discord}</div>}
                {!candidate.email && !candidate.discord && <div className="selected-email">No contact info</div>}
              </div>
            </div>
            <button
              className="selected-remove"
              onClick={() => onRemoveCandidate(candidate.id)}
              title="Remove from selection"
            >
              ×
            </button>
          </motion.div>
        ))}
      </div>

      <div className="selected-footer">
        <p className="selected-hint">
          Click a candidate to view details
        </p>
      </div>
    </div>
  );
}

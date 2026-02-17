import { motion } from 'framer-motion';
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer } from 'recharts';
import type { DatasetStats } from '@/lib/types';
import './StatsPanel.css';

interface StatsPanelProps {
  stats: DatasetStats | null;
  onCandidateClick?: (applicationId: string) => void;
}

export function StatsPanel({ stats, onCandidateClick }: StatsPanelProps) {
  if (!stats) {
    return (
      <div className="stats-panel-empty">
        <p>Initialize a conversation to see statistics</p>
      </div>
    );
  }

  const scoreData = (stats.score_distributions || []).map(dist => ({
    name: dist.criterion_id.replace(/_/g, ' '),
    mean: parseFloat(dist.mean.toFixed(2)),
    median: parseFloat(dist.median.toFixed(2)),
  }));

  return (
    <div className="stats-panel">
      <div className="stats-header">
        <h3>Current Set</h3>
        <div className="badge badge-amber mono">
          {stats.current_count.toLocaleString()} applications
        </div>
      </div>

      <div className="stats-panel-content">

      {(stats.score_distributions || []).length > 0 && (
        <div className="stats-section">
          <h4 className="stats-section-title">Score Distributions</h4>
          <div className="score-chart">
            <ResponsiveContainer width="100%" height={250}>
              <BarChart data={scoreData} margin={{ top: 10, right: 10, left: -20, bottom: 20 }}>
                <XAxis
                  dataKey="name"
                  stroke="var(--text-tertiary)"
                  style={{ fontSize: '0.75rem', fill: 'var(--text-tertiary)' }}
                  angle={-15}
                  textAnchor="end"
                  height={60}
                />
                <YAxis
                  stroke="var(--text-tertiary)"
                  style={{ fontSize: '0.75rem', fill: 'var(--text-tertiary)' }}
                />
                <Tooltip
                  contentStyle={{
                    background: 'var(--bg-elevated)',
                    border: '1px solid var(--border-medium)',
                    borderRadius: '8px',
                    fontSize: '0.875rem',
                  }}
                  labelStyle={{ color: 'var(--text-primary)', fontWeight: 600 }}
                />
                <Bar dataKey="mean" fill="var(--accent-amber)" radius={[6, 6, 0, 0]} />
                <Bar dataKey="median" fill="var(--accent-blue)" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
            <div className="chart-legend">
              <div className="legend-item">
                <span className="legend-color" style={{ background: 'var(--accent-amber)' }}></span>
                <span>Mean</span>
              </div>
              <div className="legend-item">
                <span className="legend-color" style={{ background: 'var(--accent-blue)' }}></span>
                <span>Median</span>
              </div>
            </div>
          </div>
        </div>
      )}

      {(stats.sample_applications || []).length > 0 && (
        <div className="stats-section">
          <h4 className="stats-section-title">Top 10 Candidates</h4>
          <div className="sample-applications">
            {(stats.sample_applications || []).map((app, i) => (
              <motion.div
                key={app.id}
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: i * 0.1 }}
                className="sample-app-card"
                onClick={() => onCandidateClick?.(app.id)}
                style={{ cursor: onCandidateClick ? 'pointer' : 'default' }}
              >
                <div className="sample-app-rank">#{i + 1}</div>
                <div className="sample-app-header">
                  <div className="sample-app-identity">
                    {app.key_fields?.email && (
                      <div className="identity-line">{app.key_fields.email}</div>
                    )}
                    {app.key_fields?.discord && (
                      <div className="identity-line discord">{app.key_fields.discord}</div>
                    )}
                    {!app.key_fields?.email && !app.key_fields?.discord && (
                      <div className="identity-line">No contact info</div>
                    )}
                  </div>
                  <div className="sample-app-score">
                    <span className="score-value mono">{app.total_score.toFixed(3)}</span>
                  </div>
                </div>
              </motion.div>
            ))}
          </div>
        </div>
      )}
      </div>
    </div>
  );
}

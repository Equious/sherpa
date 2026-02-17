import { motion } from 'framer-motion';
import type { DatasetStats } from '@/lib/types';
import './DataFunnel.css';

interface DataFunnelProps {
  stats: DatasetStats | null;
  initialCount?: number;
}

export function DataFunnel({ stats, initialCount }: DataFunnelProps) {
  if (!stats) {
    return (
      <div className="data-funnel-empty">
        <p>Initialize a conversation to see the filtering funnel</p>
      </div>
    );
  }

  const total = initialCount || stats.total_count || 0;
  const current = stats.current_count || 0;
  const percentage = total > 0 ? ((current / total) * 100).toFixed(1) : '0.0';
  const remaining = total - current;

  return (
    <div className="data-funnel">
      <div className="funnel-header">
        <h3>Data Funnel</h3>
        <div className="badge badge-blue mono">
          {stats.active_filters_count} filters active
        </div>
      </div>

      <div className="funnel-visual">
        <div className="funnel-stage funnel-stage-start">
          <div className="funnel-stage-label">Initial Dataset</div>
          <motion.div
            className="funnel-stage-bar"
            initial={{ width: 0 }}
            animate={{ width: '100%' }}
            transition={{ duration: 0.6, ease: 'easeOut' }}
          >
            <span className="funnel-stage-count mono">{total.toLocaleString()}</span>
          </motion.div>
        </div>

        <div className="funnel-arrow">
          <svg width="40" height="40" viewBox="0 0 40 40">
            <path
              d="M20 5 L20 25 M20 25 L12 17 M20 25 L28 17"
              stroke="var(--accent-amber)"
              strokeWidth="2"
              strokeLinecap="round"
              strokeLinejoin="round"
              fill="none"
            />
          </svg>
          <span className="funnel-arrow-label">
            -{remaining.toLocaleString()} filtered
          </span>
        </div>

        <div className="funnel-stage funnel-stage-current">
          <div className="funnel-stage-label">Current Set</div>
          <motion.div
            className="funnel-stage-bar funnel-bar-current"
            initial={{ width: 0 }}
            animate={{ width: `${percentage}%` }}
            transition={{ duration: 0.8, delay: 0.2, ease: 'easeOut' }}
          >
            <span className="funnel-stage-count mono">{current.toLocaleString()}</span>
          </motion.div>
          <div className="funnel-percentage">{percentage}% remaining</div>
        </div>
      </div>

      <div className="funnel-metrics">
        <div className="metric-card">
          <div className="metric-label">Reduction</div>
          <div className="metric-value text-gradient">
            {((1 - current / total) * 100).toFixed(1)}%
          </div>
        </div>
        <div className="metric-card">
          <div className="metric-label">Applications Removed</div>
          <div className="metric-value mono">{remaining.toLocaleString()}</div>
        </div>
      </div>
    </div>
  );
}

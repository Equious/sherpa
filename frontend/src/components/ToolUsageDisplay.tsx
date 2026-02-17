import { motion } from 'framer-motion';
import './ToolUsageDisplay.css';

interface Tool {
  name: string;
  input: any;
  result?: any;
}

interface ToolUsageDisplayProps {
  tools: Tool[];
}

export function ToolUsageDisplay({ tools }: ToolUsageDisplayProps) {
  if (!tools || tools.length === 0) return null;

  return (
    <div className="tool-usage-display">
      <div className="tool-usage-header">
        <span className="tool-icon">⚡</span>
        <span className="tool-label">Actions Taken</span>
      </div>

      <div className="tools-list">
        {tools.map((tool, index) => (
          <motion.div
            key={index}
            initial={{ opacity: 0, x: -10 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ delay: index * 0.1 }}
            className="tool-item"
          >
            <ToolDisplay tool={tool} />
          </motion.div>
        ))}
      </div>
    </div>
  );
}

function ToolDisplay({ tool }: { tool: Tool }) {
  if (tool.name === 'adjust_criterion_weight') {
    return (
      <div className="tool-weight-adjustment">
        <div className="tool-action">
          Adjusted <code>{tool.input.criterion_id}</code> weight:
          <span className="weight-change">
            → <strong>{tool.input.new_weight}x</strong>
          </span>
        </div>
        <div className="tool-reasoning">{tool.input.reasoning}</div>
      </div>
    );
  }

  if (tool.name === 'suggest_batch_removal') {
    const result = tool.result || {};
    return (
      <div className="tool-batch-removal">
        <div className="tool-action">
          Identified <strong>{result.count || 0}</strong> low-quality applications
        </div>
        <div className="tool-reasoning">{tool.input.reasoning}</div>
        {result.preview && result.preview.length > 0 && (
          <details className="removal-preview">
            <summary>View preview ({result.preview.length} shown)</summary>
            <div className="preview-list">
              {result.preview.map((app: any, i: number) => (
                <div key={i} className="preview-item">
                  {app.display_name} - Score: {app.total_score.toFixed(2)}
                </div>
              ))}
            </div>
          </details>
        )}
      </div>
    );
  }

  if (tool.name === 'get_top_candidates') {
    const result = tool.result || {};
    const candidates = result.candidates || [];
    return (
      <div className="tool-top-candidates">
        <div className="tool-action">
          Retrieved top {candidates.length} candidates
        </div>
      </div>
    );
  }

  // Generic tool display
  return (
    <div className="tool-generic">
      <div className="tool-action">
        Called <code>{tool.name}</code>
      </div>
    </div>
  );
}

import { useState } from 'react';
import './ExportButton.css';

interface ExportButtonProps {
  conversationId: string | null;
}

export function ExportButton({ conversationId }: ExportButtonProps) {
  const [isExporting, setIsExporting] = useState(false);

  const handleExport = async () => {
    if (!conversationId) return;

    setIsExporting(true);
    try {
      const response = await fetch(`/api/v2/export/${conversationId}`);
      if (!response.ok) throw new Error('Export failed');

      const data = await response.json();

      // Create formatted markdown for easy reading
      const markdown = formatAsMarkdown(data);

      // Download both JSON and Markdown
      downloadFile(JSON.stringify(data, null, 2), `conversation-${conversationId}.json`, 'application/json');
      downloadFile(markdown, `conversation-${conversationId}.md`, 'text/markdown');

      console.log('✓ Exported conversation data:', data);
    } catch (error) {
      console.error('Export error:', error);
      alert('Failed to export conversation');
    } finally {
      setIsExporting(false);
    }
  };

  const formatAsMarkdown = (data: any): string => {
    let md = `# Conversation Export (V2 - Weighted Scoring)\n\n`;
    md += `**Conversation ID:** ${data.conversation_id}\n`;
    md += `**Config:** ${data.config_name}\n`;
    md += `**Exported:** ${new Date(data.export_timestamp).toLocaleString()}\n\n`;

    md += `## Current Weights\n\n`;
    if (data.current_weights) {
      Object.entries(data.current_weights).forEach(([criterion, weight]: [string, any]) => {
        md += `- **${criterion}:** ${weight}x\n`;
      });
      md += `\n`;
    }

    md += `## Weight History\n\n`;
    if (data.weight_history && data.weight_history.length > 0) {
      data.weight_history.forEach((change: any, i: number) => {
        md += `### Weight Change ${i + 1}\n\n`;
        md += `**Criterion:** ${change.criterion_id}\n`;
        md += `**Change:** ${change.old_weight}x → ${change.new_weight}x\n`;
        md += `**Reasoning:** ${change.reasoning}\n\n`;
        md += `---\n\n`;
      });
    } else {
      md += `No weight adjustments made yet.\n\n`;
    }

    md += `## Conversation Messages\n\n`;
    if (data.conversation_history && data.conversation_history.length > 0) {
      data.conversation_history.forEach((msg: any, i: number) => {
        const content = typeof msg.content === 'string' ? msg.content : JSON.stringify(msg.content);
        md += `**${msg.role === 'user' ? 'User' : 'Assistant'}:** ${content.substring(0, 500)}${content.length > 500 ? '...' : ''}\n\n`;
      });
    }

    md += `## Removed Applications\n\n`;
    md += `**Count:** ${data.removed_ids?.length || 0}\n\n`;

    md += `## Top 50 Final Candidates\n\n`;
    if (data.final_candidates && data.final_candidates.length > 0) {
      data.final_candidates.slice(0, 10).forEach((candidate: any, i: number) => {
        md += `${i + 1}. **${candidate.display_name}** (${candidate.identifier})\n`;
        md += `   - Weighted Score: ${candidate.weighted_score?.toFixed(3) || 'N/A'}\n`;
        md += `   - ID: ${candidate.id}\n\n`;
      });
      if (data.final_candidates.length > 10) {
        md += `... and ${data.final_candidates.length - 10} more candidates\n\n`;
      }
    }

    return md;
  };

  const downloadFile = (content: string, filename: string, type: string) => {
    const blob = new Blob([content], { type });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = filename;
    link.click();
    URL.revokeObjectURL(url);
  };

  if (!conversationId) return null;

  return (
    <button
      onClick={handleExport}
      disabled={isExporting}
      className="export-button"
      title="Export conversation for debugging"
    >
      <svg width="20" height="20" viewBox="0 0 20 20" fill="none">
        <path
          d="M10 3v10M10 13l-3-3M10 13l3-3M4 17h12"
          stroke="currentColor"
          strokeWidth="2"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
      </svg>
      {isExporting ? 'Exporting...' : 'Export Debug Data'}
    </button>
  );
}

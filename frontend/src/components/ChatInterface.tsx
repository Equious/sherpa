import { useState, useRef, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import ReactMarkdown from 'react-markdown';
import type { ChatMessage } from '@/lib/types';
import { ToolUsageDisplay } from './ToolUsageDisplay';
import ApplicationModal from './ApplicationModal';
import './ChatInterface.css';

interface ChatInterfaceProps {
  messages: ChatMessage[];
  onSendMessage: (message: string) => void;
  isLoading: boolean;
  goalReached: boolean;
  conversationId: string;
}

export function ChatInterface({ messages, onSendMessage, isLoading, goalReached, conversationId }: ChatInterfaceProps) {
  const [input, setInput] = useState('');
  const [modalOpen, setModalOpen] = useState(false);
  const [selectedAppIds, setSelectedAppIds] = useState<string[]>([]);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (input.trim() && !isLoading) {
      onSendMessage(input.trim());
      setInput('');
      inputRef.current?.focus();
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSubmit(e);
    }
  };

  const extractApplicationIds = (toolsUsed: any[]): string[] => {
    if (!toolsUsed || toolsUsed.length === 0) return [];

    for (const tool of toolsUsed) {
      if (tool.name === 'suggest_batch_removal' && tool.result?.application_ids) {
        return tool.result.application_ids;
      }
    }
    return [];
  };

  const handleViewApplications = (appIds: string[]) => {
    setSelectedAppIds(appIds);
    setModalOpen(true);
  };

  return (
    <div className="chat-interface">
      <div className="chat-header">
        <div className="chat-header-content">
          <h2>Conversational Filter</h2>
          <p className="chat-subtitle">AI-guided data refinement</p>
        </div>
      </div>

      <div className="chat-messages">
        <AnimatePresence mode="popLayout">
          {messages.map((message, index) => (
            <motion.div
              key={index}
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, scale: 0.95 }}
              transition={{ duration: 0.3, delay: index * 0.05 }}
              className={`message message-${message.role}`}
            >
              <div className="message-header">
                <span className="message-role">
                  {message.role === 'user' ? 'You' : 'AI Filter'}
                </span>
                <span className="message-time">
                  {message.timestamp.toLocaleTimeString()}
                </span>
              </div>

              <div className="message-content">
                {message.role === 'assistant' ? (
                  <ReactMarkdown>{message.content}</ReactMarkdown>
                ) : (
                  message.content
                )}
              </div>

              {message.tools_used && message.tools_used.length > 0 && (
                <>
                  <ToolUsageDisplay tools={message.tools_used} />
                  {(() => {
                    const appIds = extractApplicationIds(message.tools_used);
                    if (appIds.length > 0) {
                      return (
                        <button
                          className="view-applications-btn"
                          onClick={() => handleViewApplications(appIds)}
                        >
                          <svg width="16" height="16" viewBox="0 0 16 16" fill="none">
                            <path
                              d="M8 3C4.5 3 1.5 5.5 1 8c.5 2.5 3.5 5 7 5s6.5-2.5 7-5c-.5-2.5-3.5-5-7-5z"
                              stroke="currentColor"
                              strokeWidth="1.5"
                              strokeLinecap="round"
                              strokeLinejoin="round"
                            />
                            <circle
                              cx="8"
                              cy="8"
                              r="2"
                              stroke="currentColor"
                              strokeWidth="1.5"
                              strokeLinecap="round"
                              strokeLinejoin="round"
                            />
                          </svg>
                          View {appIds.length} Application{appIds.length !== 1 ? 's' : ''}
                        </button>
                      );
                    }
                    return null;
                  })()}
                </>
              )}

              {message.reasoning && (
                <details className="message-reasoning">
                  <summary>View AI thinking</summary>
                  <p>{message.reasoning}</p>
                </details>
              )}

              {message.filters_applied && message.filters_applied.length > 0 && (
                <div className="message-filters">
                  <div className="filters-label">Filters applied:</div>
                  {message.filters_applied.map((filter, i) => (
                    <div key={i} className="filter-chip">
                      <code>{filter.field}</code> {filter.operator} <code>{String(filter.value)}</code>
                    </div>
                  ))}
                </div>
              )}
            </motion.div>
          ))}
        </AnimatePresence>

        {isLoading && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            className="message message-assistant loading"
          >
            <div className="message-header">
              <span className="message-role">AI Filter</span>
            </div>
            <div className="loading-indicator">
              <span className="loading-dot"></span>
              <span className="loading-dot"></span>
              <span className="loading-dot"></span>
            </div>
          </motion.div>
        )}

        <div ref={messagesEndRef} />
      </div>

      <form onSubmit={handleSubmit} className="chat-input-form">
        <textarea
          ref={inputRef}
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder="Type your response..."
          className="chat-input"
          disabled={isLoading}
          rows={1}
        />
        <button
          type="submit"
          className="chat-submit"
          disabled={!input.trim() || isLoading}
        >
          <svg width="20" height="20" viewBox="0 0 20 20" fill="none">
            <path
              d="M3 10L17 10M17 10L11 4M17 10L11 16"
              stroke="currentColor"
              strokeWidth="2"
              strokeLinecap="round"
              strokeLinejoin="round"
            />
          </svg>
        </button>
      </form>

      <ApplicationModal
        isOpen={modalOpen}
        onClose={() => setModalOpen(false)}
        applicationIds={selectedAppIds}
        conversationId={conversationId}
        onSendMessage={onSendMessage}
      />
    </div>
  );
}

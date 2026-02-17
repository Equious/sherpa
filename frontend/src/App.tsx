import { useState, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { useConversation } from './hooks/useConversation';
import { InitializeScreen } from './components/InitializeScreen';
import { ChatInterface } from './components/ChatInterface';
import { DataFunnel } from './components/DataFunnel';
import { StatsPanel } from './components/StatsPanel';
import { ExportButton } from './components/ExportButton';
import { ActiveFilters } from './components/ActiveFilters';
import { SelectedCandidates } from './components/SelectedCandidates';
import ApplicationDetailModal from './components/ApplicationDetailModal';
import './App.css';

function App() {
  const {
    conversationId,
    messages,
    stats,
    isLoading,
    error,
    goalReached,
    activeFilters,
    sessionChecked,
    restoredSelectedIds,
    initialize,
    sendMessage,
    removeFilter,
    clearAllFilters,
    updateStats,
    clearSession,
    restoreSession,
  } = useConversation();

  const [initialCount, setInitialCount] = useState<number | undefined>();
  const [selectedApplications, setSelectedApplications] = useState<Set<string>>(new Set());
  const [modalOpen, setModalOpen] = useState(false);
  const [selectedAppId, setSelectedAppId] = useState<string | null>(null);
  const [showSelected, setShowSelected] = useState(false);

  useEffect(() => {
    if (stats && !initialCount) {
      setInitialCount(stats.total_count);
    }
  }, [stats, initialCount]);

  // Restore selected applications from session
  useEffect(() => {
    if (restoredSelectedIds) {
      setSelectedApplications(new Set(restoredSelectedIds));
    }
  }, [restoredSelectedIds]);

  const handleCandidateClick = (appId: string) => {
    setSelectedAppId(appId);
    setModalOpen(true);
  };

  const handleToggleSelect = async (appId: string) => {
    const newSet = new Set(selectedApplications);
    if (newSet.has(appId)) {
      newSet.delete(appId);
    } else {
      newSet.add(appId);
    }
    setSelectedApplications(newSet);

    // Update the backend to filter out selected candidates
    try {
      const response = await fetch('http://localhost:8000/api/v2/update-selected', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          conversation_id: conversationId,
          selected_ids: Array.from(newSet)
        })
      });

      if (response.ok) {
        const data = await response.json();
        // Update stats to reflect the filtered dataset (excluding selected)
        if (data.current_stats) {
          updateStats(data.current_stats);
        }
      }
    } catch (err) {
      console.error('Failed to update selected filter:', err);
    }
  };

  // Show loading screen while checking for existing session
  if (!sessionChecked) {
    return (
      <InitializeScreen
        onInitialize={() => {}}
        isLoading={true}
        error={null}
      />
    );
  }

  // Show initialize screen if no active conversation
  if (!conversationId) {
    return (
      <InitializeScreen
        onInitialize={(configPath, datasetPath) => {
          initialize(configPath, datasetPath);
        }}
        isLoading={isLoading}
        error={error}
      />
    );
  }

  return (
    <div className="app">
      <header className="app-header">
        <div className="header-content">
          <h1 className="header-title">
            <span className="text-gradient">Conversational Filter</span>
          </h1>
          <div className="header-meta">
            <button
              className={`view-toggle ${showSelected ? 'active' : ''}`}
              onClick={() => setShowSelected(!showSelected)}
            >
              <svg width="16" height="16" viewBox="0 0 24 24" fill={showSelected ? 'currentColor' : 'none'}>
                <path
                  d="M12 2L15.09 8.26L22 9.27L17 14.14L18.18 21.02L12 17.77L5.82 21.02L7 14.14L2 9.27L8.91 8.26L12 2Z"
                  stroke="currentColor"
                  strokeWidth="2"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                />
              </svg>
              <span>Selected ({selectedApplications.size})</span>
            </button>
            <button
              className="view-toggle"
              onClick={async () => {
                if (window.confirm('Start a new session? This will clear all current progress.')) {
                  await clearSession();
                  setSelectedApplications(new Set());
                  setInitialCount(undefined);
                  window.location.reload();
                }
              }}
              title="Start a new session"
            >
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor">
                <path
                  d="M12 2v4m0 12v4M4.93 4.93l2.83 2.83m8.48 8.48l2.83 2.83M2 12h4m12 0h4M4.93 19.07l2.83-2.83m8.48-8.48l2.83-2.83"
                  strokeWidth="2"
                  strokeLinecap="round"
                />
              </svg>
              <span>New Session</span>
            </button>
            <ExportButton conversationId={conversationId} />
            <div className="badge badge-blue mono">
              Session: {conversationId.substring(0, 8)}
            </div>
          </div>
        </div>
      </header>

      <main className="app-main">
        <AnimatePresence mode="wait">
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="app-grid"
          >
            <div className="grid-sidebar-left">
              {showSelected ? (
                <SelectedCandidates
                  selectedIds={selectedApplications}
                  conversationId={conversationId}
                  onViewCandidate={handleCandidateClick}
                  onRemoveCandidate={handleToggleSelect}
                />
              ) : (
                <ActiveFilters
                  filters={activeFilters}
                  onRemoveFilter={removeFilter}
                  onClearAll={clearAllFilters}
                />
              )}
            </div>

            <div className="grid-chat">
              <ChatInterface
                messages={messages}
                onSendMessage={sendMessage}
                isLoading={isLoading}
                goalReached={goalReached}
                conversationId={conversationId}
              />
            </div>

            <div className="grid-sidebar-right">
              <div className="sidebar-section">
                <DataFunnel stats={stats} initialCount={initialCount} />
              </div>
              <div className="sidebar-section sidebar-section-stats">
                <StatsPanel stats={stats} onCandidateClick={handleCandidateClick} />
              </div>
            </div>
          </motion.div>
        </AnimatePresence>
      </main>

      {selectedAppId && (
        <ApplicationDetailModal
          isOpen={modalOpen}
          onClose={() => setModalOpen(false)}
          applicationId={selectedAppId}
          conversationId={conversationId}
          isSelected={selectedApplications.has(selectedAppId)}
          onToggleSelect={handleToggleSelect}
        />
      )}
    </div>
  );
}

export default App;

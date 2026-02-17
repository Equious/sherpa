import { useState, useCallback, useEffect } from 'react';
import { initializeConversation, sendChatMessage } from '@/api/client';
import type { ChatMessage, DatasetStats, ConversationState } from '@/lib/types';

export function useConversation() {
  const [conversationId, setConversationId] = useState<string | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [stats, setStats] = useState<DatasetStats | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [goalReached, setGoalReached] = useState(false);
  const [activeFilters, setActiveFilters] = useState<any[]>([]);
  const [sessionChecked, setSessionChecked] = useState(false);
  const [restoredSelectedIds, setRestoredSelectedIds] = useState<string[] | null>(null);

  const initialize = useCallback(async (configPath: string, datasetPath: string) => {
    setIsLoading(true);
    setError(null);

    try {
      const response = await initializeConversation(configPath, datasetPath);

      setConversationId(response.conversation_id);
      setStats(response.first_question.current_stats);

      setMessages([{
        role: 'assistant',
        content: response.first_question.question,
        reasoning: response.first_question.thinking,
        tools_used: response.first_question.tools_used,
        stats: response.first_question.current_stats,
        timestamp: new Date(),
      }]);

      setIsLoading(false);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to initialize');
      setIsLoading(false);
    }
  }, []);

  const sendMessage = useCallback(async (content: string) => {
    if (!conversationId) return;

    // Add user message
    const userMessage: ChatMessage = {
      role: 'user',
      content,
      timestamp: new Date(),
    };
    setMessages(prev => [...prev, userMessage]);

    setIsLoading(true);
    setError(null);

    try {
      const response = await sendChatMessage(conversationId, content);

      setStats(response.current_stats);
      setGoalReached(response.goal_reached);

      // Add assistant response
      const assistantMessage: ChatMessage = {
        role: 'assistant',
        content: response.question || 'Goal reached! Here are your filtered applications.',
        reasoning: response.thinking,
        tools_used: response.tools_used,
        stats: response.current_stats,
        timestamp: new Date(),
      };

      setMessages(prev => [...prev, assistantMessage]);

      // Track active filters
      if (response.filters_applied && response.filters_applied.length > 0) {
        setActiveFilters(prev => [...prev, ...response.filters_applied]);
      }

      setIsLoading(false);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to send message');
      setIsLoading(false);
    }
  }, [conversationId]);

  const removeFilter = useCallback(async (filterId: number) => {
    if (!conversationId) return;

    try {
      const response = await fetch('http://localhost:8000/api/v2/remove-filter', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          conversation_id: conversationId,
          filter_id: filterId
        })
      });

      if (!response.ok) throw new Error('Failed to remove filter');

      const data = await response.json();
      setStats(data.current_stats);
      setActiveFilters(data.active_filters);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to remove filter');
    }
  }, [conversationId]);

  const clearAllFilters = useCallback(async () => {
    if (!conversationId) return;

    try {
      const response = await fetch('http://localhost:8000/api/v2/clear-all-filters', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          conversation_id: conversationId
        })
      });

      if (!response.ok) throw new Error('Failed to clear filters');

      const data = await response.json();
      setStats(data.current_stats);
      setActiveFilters([]);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to clear filters');
    }
  }, [conversationId]);

  const updateStats = useCallback((newStats: DatasetStats) => {
    setStats(newStats);
  }, []);

  const restoreSession = useCallback(async () => {
    setIsLoading(true);
    setError(null);

    try {
      const response = await fetch('http://localhost:8000/api/v2/session/restore', {
        method: 'POST'
      });

      if (!response.ok) {
        // No session to restore, that's okay
        setSessionChecked(true);
        setIsLoading(false);
        return null;
      }

      const data = await response.json();

      setConversationId(data.conversation_id);
      setStats(data.current_stats);
      setActiveFilters(data.active_filters || []);
      setRestoredSelectedIds(data.selected_ids || []);

      // Reconstruct messages from conversation history
      const restoredMessages: ChatMessage[] = [];
      for (let i = 0; i < data.conversation_history.length; i++) {
        const msg = data.conversation_history[i];
        restoredMessages.push({
          role: msg.role,
          content: Array.isArray(msg.content) ? '' : msg.content,
          timestamp: new Date()
        });
      }
      setMessages(restoredMessages);

      setSessionChecked(true);
      setIsLoading(false);
      return data;
    } catch (err) {
      setSessionChecked(true);
      setIsLoading(false);
      return null;
    }
  }, []);

  const clearSession = useCallback(async () => {
    try {
      await fetch('http://localhost:8000/api/v2/session/clear', {
        method: 'POST'
      });

      // Reset local state
      setConversationId(null);
      setMessages([]);
      setStats(null);
      setActiveFilters([]);
      setRestoredSelectedIds(null);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to clear session');
    }
  }, []);

  // Check for existing session on mount
  useEffect(() => {
    const checkAndRestore = async () => {
      const response = await fetch('http://localhost:8000/api/v2/session/check');
      const data = await response.json();

      if (data.has_session) {
        await restoreSession();
      } else {
        setSessionChecked(true);
      }
    };

    checkAndRestore();
  }, [restoreSession]);

  return {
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
  };
}

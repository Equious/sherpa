import type {
  InitializeRequest,
  InitializeResponse,
  ChatRequest,
  ChatResponse,
  DatasetStats
} from '@/lib/types';

const API_BASE = '/api/v2';

export async function initializeConversation(
  configPath: string,
  datasetPath: string
): Promise<InitializeResponse> {
  const response = await fetch(`${API_BASE}/initialize`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      config_path: configPath,
      dataset_path: datasetPath,
    } as InitializeRequest),
  });

  if (!response.ok) {
    throw new Error(`Failed to initialize: ${response.statusText}`);
  }

  return response.json();
}

export async function sendChatMessage(
  conversationId: string,
  userMessage: string
): Promise<ChatResponse> {
  const response = await fetch(`${API_BASE}/chat`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      conversation_id: conversationId,
      message: userMessage,
    }),
  });

  if (!response.ok) {
    throw new Error(`Failed to send message: ${response.statusText}`);
  }

  return response.json();
}

export async function getStats(conversationId: string): Promise<DatasetStats> {
  const response = await fetch(`${API_BASE}/stats/${conversationId}`);

  if (!response.ok) {
    throw new Error(`Failed to get stats: ${response.statusText}`);
  }

  return response.json();
}

export async function explainDecision(
  conversationId: string,
  applicationId: string
): Promise<{ explanation: string }> {
  const response = await fetch(`${API_BASE}/explain`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      conversation_id: conversationId,
      application_id: applicationId,
    }),
  });

  if (!response.ok) {
    throw new Error(`Failed to get explanation: ${response.statusText}`);
  }

  return response.json();
}

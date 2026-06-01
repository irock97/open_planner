import type { ChatResponse, GoalItem, HumanRequest, TaskItem } from "./types";

const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers ?? {})
    },
    cache: "no-store"
  });

  if (!response.ok) {
    throw new Error(`API request failed: ${response.status}`);
  }

  return response.json() as Promise<T>;
}

export function sendChatMessage(message: string, conversationId?: string): Promise<ChatResponse> {
  return request<ChatResponse>("/api/chat", {
    method: "POST",
    body: JSON.stringify({ message, conversation_id: conversationId })
  });
}

export function answerHumanRequest(
  requestId: string,
  response: Record<string, unknown>
): Promise<HumanRequest> {
  return request<HumanRequest>(`/api/human-requests/${requestId}/answer`, {
    method: "POST",
    body: JSON.stringify({ response })
  });
}

export function fetchPendingHumanRequest(): Promise<HumanRequest | null> {
  return request<HumanRequest | null>("/api/human-requests/pending");
}

export function fetchTodayTasks(): Promise<TaskItem[]> {
  return request<TaskItem[]>("/api/tasks/today");
}

export function fetchGoals(): Promise<GoalItem[]> {
  return request<GoalItem[]>("/api/tasks/goals");
}

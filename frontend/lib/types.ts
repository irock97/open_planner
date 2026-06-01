export type ChatResponse = {
  conversation_id: string;
  messages: AssistantMessageBlock[];
  human_request: HumanRequest | null;
  changed_resources: string[];
};

export type AssistantMessageBlock = {
  type: "text" | "search_results" | "action_summary" | "human_request" | "unsupported" | "error";
  content: Record<string, unknown>;
};

export type HumanRequest = {
  id: string;
  kind: "clarify" | "confirm" | "choose";
  prompt: string;
  options: Array<{ label: string; value: string; payload?: Record<string, unknown> }>;
  status: string;
  response?: Record<string, unknown> | null;
};

export type TaskItem = {
  id: string;
  title: string;
  status: string;
  due_at: string | null;
};

export type GoalItem = {
  id: string;
  title: string;
  status: string;
};

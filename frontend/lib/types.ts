export type ChatResponse = {
  conversation_id: string;
  response: string;
  pending_confirmation: boolean;
  draft_plan: { goal_title: string; tasks: string[] } | null;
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

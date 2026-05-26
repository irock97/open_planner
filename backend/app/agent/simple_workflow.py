from sqlmodel import Session

from app.agent.schemas import AgentState, UserEvent
from app.tasks.service import create_goal_with_tasks, create_simple_task


VISA_TASKS = [
    "确认签证类型和材料清单",
    "整理护照、照片、身份证明",
    "准备在职、在读或财务证明",
    "填写申请表",
    "检查并补齐材料",
]


class SimpleAgentWorkflow:
    def __init__(self, session: Session):
        self.session = session

    def run(self, state: AgentState) -> AgentState:
        state.intent = self._classify_intent(state.user_input)
        if state.intent == "create_goal":
            return self._draft_goal_plan(state)
        task = create_simple_task(self.session, title=state.user_input, due_at=None)
        state.pending_confirmation = False
        state.response = f"已创建任务：{task.title}"
        return state

    def resume(self, state: AgentState, event: UserEvent) -> AgentState:
        if event.type == "confirm" and state.draft_plan is not None:
            goal = create_goal_with_tasks(
                self.session,
                title=state.draft_plan["goal_title"],
                task_titles=state.draft_plan["tasks"],
            )
            state.pending_confirmation = False
            state.response = f"已创建目标：{goal.title}"
            return state
        if event.type == "cancel":
            state.pending_confirmation = False
            state.response = "已取消创建。"
            return state
        state.response = "请确认、修改或取消这个计划。"
        return state

    def _classify_intent(self, text: str) -> str:
        if "搞定" in text or "准备" in text:
            return "create_goal"
        return "create_task"

    def _draft_goal_plan(self, state: AgentState) -> AgentState:
        state.draft_plan = {
            "goal_title": state.user_input,
            "tasks": VISA_TASKS,
        }
        state.pending_confirmation = True
        task_lines = "\n".join(f"{index}. {task}" for index, task in enumerate(VISA_TASKS, 1))
        state.response = f"建议拆成这些任务：\n{task_lines}\n是否创建这些任务？"
        return state

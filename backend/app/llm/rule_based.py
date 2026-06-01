import json

from app.llm.schemas import LLMCapabilities, LLMRequest, LLMResponse


class RuleBasedLLMProvider:
    name = "rule_based"
    capabilities = LLMCapabilities(supports_structured_output=True, supports_json_mode=True)

    def generate(self, request: LLMRequest) -> LLMResponse:
        if request.purpose == "understand_request":
            text = _last_user_message(request)
            return LLMResponse(text="", parsed=_understand(text))
        if request.purpose == "plan_steps":
            state = json.loads(_last_user_message(request))
            return LLMResponse(text="", parsed={"planned_tool_calls": _plan(state)})
        if request.purpose == "respond":
            state = json.loads(_last_user_message(request))
            return LLMResponse(text=_respond(state))
        return LLMResponse(text="", parsed={})


def _last_user_message(request: LLMRequest) -> str:
    for message in reversed(request.messages):
        if message.role == "user":
            return message.content
    return ""


def _understand(text: str) -> dict:
    needs_action = any(keyword in text for keyword in ["提醒", "准备", "搞定", "记住"])
    return {
        "user_goal": text,
        "request_kind": "goal" if _is_goal_like(text) else "task" if needs_action else "chat",
        "required_capabilities": ["tasks"] if needs_action else [],
        "missing_information": [],
        "needs_search": False,
        "needs_internal_action": needs_action,
        "confidence": 0.8,
        "unsupported_reason": None,
    }


def _plan(state: dict) -> list[dict]:
    text = state.get("user_input", "")
    if _is_goal_like(text):
        return [
            {
                "tool_name": "goal_tool",
                "action_name": "create_goal",
                "payload": {"title": text},
                "risk_level": "confirm_required",
                "reason": "goal-like request requires confirmation",
            }
        ]
    if "提醒" in text:
        return [
            {
                "tool_name": "task_tool",
                "action_name": "create_task",
                "payload": {"title": text},
                "risk_level": "low_write",
                "reason": "single task request",
            }
        ]
    return []


def _respond(state: dict) -> str:
    for item in state.get("tool_calls", []):
        result = item.get("result", {})
        if result.get("status") == "success":
            return result.get("summary") or "已处理。"
        if result.get("status") == "rejected":
            return result.get("error_message") or "当前不支持该操作。"
    return "我可以帮你处理任务、提醒和计划。"


def _is_goal_like(text: str) -> bool:
    return any(keyword in text for keyword in ["准备", "搞定", "签证"])

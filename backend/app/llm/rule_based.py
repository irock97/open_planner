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
    is_file_edit = _is_file_edit(text)
    needs_action = (
        any(keyword in text for keyword in ["提醒", "准备", "搞定", "记住"]) or is_file_edit
    )
    if is_file_edit:
        request_kind = "file_edit"
        required_capabilities = ["files"]
        unsupported_reason = "V1 当前不支持直接修改本地文件。我可以先帮你整理修改方案。"
    else:
        request_kind = "goal" if _is_goal_like(text) else "task" if needs_action else "chat"
        required_capabilities = _required_capabilities(text, needs_action)
        unsupported_reason = None
    return {
        "user_goal": text,
        "request_kind": request_kind,
        "required_capabilities": required_capabilities,
        "missing_information": [],
        "needs_search": False,
        "needs_internal_action": needs_action,
        "confidence": 0.8,
        "unsupported_reason": unsupported_reason,
    }


def _plan(state: dict) -> list[dict]:
    text = state.get("user_input", "")
    if _is_file_edit(text):
        return [
            {
                "tool_name": "file_tool",
                "action_name": "edit_file",
                "payload": {"path": ""},
                "risk_level": "unsupported_or_external",
                "reason": "file edits are unsupported in V1",
            }
        ]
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
    if "记住" in text:
        return [
            {
                "tool_name": "memory_tool",
                "action_name": "save_memory",
                "payload": {
                    "key": "preference.important_tasks_time",
                    "value": {"text": _memory_text(text)},
                    "category": "preference",
                },
                "risk_level": "confirm_required",
                "reason": "memory writes require confirmation",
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


def _is_file_edit(text: str) -> bool:
    return "修改" in text and "文件" in text


def _required_capabilities(text: str, needs_action: bool) -> list[str]:
    if "记住" in text:
        return ["memory"]
    if needs_action:
        return ["tasks"]
    return []


def _memory_text(text: str) -> str:
    stripped = text.strip()
    if stripped.startswith("记住"):
        return stripped.removeprefix("记住").strip()
    return stripped

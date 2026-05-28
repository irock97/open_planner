from typing import Literal

from pydantic import BaseModel

PolicyDecisionValue = Literal["allow", "clarify", "choose", "confirm", "reject"]


class PolicyDecision(BaseModel):
    decision: PolicyDecisionValue
    reason: str

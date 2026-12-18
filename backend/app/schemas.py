
from pydantic import BaseModel, Field
from typing import Literal


FailureScenario = Literal[
    "wrong_order_selection",
    "validator_false_approval",
    "processor_ignores_validation",
    "stale_order_mapping",
]


class WorkflowRequest(BaseModel):
    customer_id: str = "CUST-100"

    requested_order_id: str = "ORD-1047"

    candidate_order_ids: list[str] = Field(
        default_factory=lambda: ["ORD-1042", "ORD-1047"]
    )

    refund_amount: int | None = Field(default=None, gt=0, strict=True)

    inject_failure: bool = True

    memory_enabled: bool = True

    failure_scenario: FailureScenario = "wrong_order_selection"


class ApprovalRequest(BaseModel):
    approved: bool

    reviewer_note: str = Field(
        min_length=5,
        max_length=1000
    )


class ReflectRequest(BaseModel):
    query: str = Field(
        min_length=5,
        max_length=2000
    )

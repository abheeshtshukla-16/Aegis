from pydantic import BaseModel,Field,field_validator
from typing import List, Optional,Literal
from langchain_core.messages import BaseMessage,HumanMessage

class Complaint(BaseModel):
    user_complaint : str

class AesgisState(BaseModel):
    messages : List[BaseMessage] = Field(default_factory=list)
    refund_amount : Optional[float] = Field(default=None, description="Requested Redfund Amount")
    intent : Optional[Literal[
        "refund_request",
        "order_tracking",
        "product_question",
        "order_replace",
        "general_chat"
    ]] = None
    reason : Optional[str] = Field(default=None)
    order_id : Optional[str] = Field(default=None)
    risk_score : int = Field(default=0,ge=0, le=100,description= "A risk score of 0-100 anything above 50 triggers a Human in the loop review")
    requires_human_review : bool = Field(default=False)
    managers_decision : Optional[Literal["Approve","Reject"]] = None
    is_valid_request : Optional[bool]
    rejection_reason : Optional[str]

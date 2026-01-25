from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage
from pydantic import BaseModel, Field
from typing import Literal, Optional
from src.states import AesgisState
from src.tools import(
    process_refund_tool,
    process_lookup_tool,
    process_replacement_tool,
    policy_rag_tool
)

llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)
safe_tools = [process_lookup_tool,process_replacement_tool,policy_rag_tool]
llm_with_tools  = llm.bind_tools(safe_tools)

class IntentSchema(BaseModel):
    """It is the Form which the llm has to fill in the Classifying node where the users request is being classified"""
    intent : Literal[
        "refund_request",
        "order_tracking",
        "product_question",
        "order_replace",
        "general_chat"
    ]
    refund_amount : Optional[float] = Field(description= "extract amount of refund requested in USD, Example: 50.00")
    order_id : Optional[str] = Field(description="Extract the Order id from the message, Example : ORD-123")
    reason : Optional[str] = Field(description="Extract the users reason to ask for the request")

class ValidationSchema(BaseModel):
    """ The form the judge node fills out"""
    is_valid : bool = Field(description=" Is this reason valid under the compnaies policy for a refund")
    rejection_reason : Optional[str] = Field(description="If rejected,explain why")

def classifying_node(state: AesgisState):
    """
    Extract the Intent, Order ID, Reason (if the intent is of a refund) and Amount (if the intent is of a refund)
    """
    structured_llm = llm.with_structured_output(IntentSchema)
    user_message = state.messages[-1].content
    result = structured_llm.invoke(user_message)
    return {
        "intent": result.intent,
        "refund_amount": result.refund_amount,
        "reason": result.reason or "No reason provided",
        "order_id": result.order_id
    }

def validating_refund_node(state : AesgisState):
    """
    check if the reason extracted from the users message is actually a valid refund request or not
    """
    policy = """
            VALID REASONS: Damaged item, Wrong item sent, Defective, Never arrived.
            INVALID REASONS: Changed mind, Found cheaper, Color mismatch (unless wrong item), Buyer's remorse.
            """
    prompt = f"Is this User Reason: '{state.reason}. Valid? under the companies policy : {policy}"
    judge_result = llm.with_structured_output(ValidationSchema).invoke(prompt)

    if judge_result.is_valid:
        print("Judge: Reason Accepted")
        return {"is_valid_request": True}
    else:
        print(f"Judge: Reason is Invalid because {judge_result.rejection_reason}")
        return {
            "is_valid_request": False,
            "rejection_reason": judge_result.rejection_reason
        }

def execute_refund_node(state: AesgisState):
    """
    Call the process refund tool and initiate a refund for the item.
    """
    print(f"executing a refund for {state.refund_amount} for {state.order_id}")

    result = process_refund_tool.invoke({
        "amount": state.refund_amount,
        "reason" : state.reason,
        "charge_id" : "ch_mock_transaction",
        "order_id" : state.order_id
    })
    return {"messages": [HumanMessage(content=f"System Action: {result}")]}
    
def check_policy_node(state: AesgisState):
    """
    Check if the apunt for the refund is actually safe for the automated refund or not
    """
    print("Doing a Policy Check")
    risk_score = 0
    amount = state.refund_amount or 0.0
    if amount >= 100:
        risk_score += 50
    if amount >= 50:
        risk_score += 30
    reason = state.reason.lower() if state.reason else ""
    suspicious_words = ["refund","not delivered","missing item","empty box","damaged","defective","tampered","stale","spoiled","compensation"]
    if any(word in reason for word in suspicious_words):
        risk_score +=40
    
    user_refunds_in_7_days = 0
    if user_refunds_in_7_days > 2:
        risk_score += 100
    print(f"Final risk score is {risk_score}/100")

    if risk_score > 50:
        return {"risk_score": risk_score, "requires_human_review": True}
    return {"risk_score": risk_score, "requires_human_review": False}

def human_review_node(state: AesgisState):
    """
    This is the human review node, we pause BEFORE this node and when we resume this node
    reads you Decision
    """
    decision = state.managers_decision

    if decision == "Approve" or "approve":
        return{"requires_human_review": False}
    return {"requires_human_review": True}

def response_node(state: AesgisState):
    """
    Chat Node,Handles Rejections,general questions adn confirmation messages
    """
    if state.is_valid_request is False:
        rejection_msg = f"System Note: The user's refund was denied because: {state.rejection_reason}. Politely explain this to them."
        messages = state.messages + [SystemMessage(content=rejection_msg)]
        response = llm.invoke(messages)
    else:
        response = llm_with_tools.invoke(state.messages)
    return {"messages":[response]}

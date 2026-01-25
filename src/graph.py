from langgraph.graph import StateGraph, END
from langgraph.prebuilt import ToolNode, tools_condition
from langgraph.checkpoint.memory import MemorySaver
from src.states import AesgisState
from src.tools import process_lookup_tool, process_replacement_tool, policy_rag_tool
from src.nodes import (
    classifying_node,
    validating_refund_node,
    check_policy_node,
    execute_refund_node,
    response_node,
    human_review_node
)

def route_after_classification(state: AesgisState):
    """
    Decides the route which it has to take after classifying what is the users intent refer to the picture in the readme for 
    a clear understanding of the flopw of this graph
    """
    if state.intent == "refund_request":
        return "judge"
    return "response"

def route_after_judge(state: AesgisState):
    """
    Decides based on the Judge's Verdict if the judge gives check policy then it moves to the policy check node otherwise rejects it and 
    moves towards the repsonse node
    """
    if state.is_valid_request:
        return "check_policy"
    return "response"

def route_after_policy(state: AesgisState):
    """
    If the amount asked is less than the threshold that i have hardocded right now 100$ the refund will be initiated if it is not 
    it will be sent to the human review node
    """
    if state.requires_human_review:
        return "human_review"
    return execute_refund_node

def route_after_human(state: AesgisState):
    """
    The graph after the HITL review can either execute the refund or can just go to the repsonse node
    """
    if not state.requires_human_review:
        return "execute_refund"
    return "response"

workflow = StateGraph(AesgisState)
workflow.add_node("classify", classifying_node)
workflow.add_node("judge", validating_refund_node)
workflow.add_node("check_policy", check_policy_node)
workflow.add_node("human_review", human_review_node)
workflow.add_node("response", response_node)
workflow.add_node("tools", ToolNode([process_lookup_tool, process_replacement_tool,policy_rag_tool]))

workflow.set_entry_point("classify")
workflow.add_conditional_edges(
    "classify",
    route_after_classification,
    {
        "judge": "judge",
        "response" : "response"
    }
)
workflow.add_conditional_edges(
    "judge",
    route_after_judge,
    {
        "check_policy" : "check_policy",
        "response" : "response"
    }
)
workflow.add_conditional_edges(
    "human_review",
    route_after_human,
    {
        "execute_refund" : "execute_refund",
        "response" : "response"
    }
)
workflow.add_edge("execute_refund", "response")
workflow.add_conditional_edges(
    "response",
    tools_condition,
    {
        "tools": "tools",
        END: END
    }
)
workflow.add_edge("tools", "response")
checkpointer = MemorySaver()

app = workflow.compile(
    checkpointer=checkpointer,
    interrupt_before=["human_review"]
)
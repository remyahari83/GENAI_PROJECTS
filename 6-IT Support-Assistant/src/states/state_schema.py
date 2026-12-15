from typing import Optional, TypedDict, Annotated, List
from langchain_core.messages import AnyMessage
from langgraph.graph.message import add_messages

class GraphState(TypedDict):

    messages: Annotated[List[AnyMessage], add_messages]

    user_query: str
    keywords: List[str]
    solution_notes: str
    summary: str
    next_step: str
    review_feedback: str
    iteration_count: int
    requestor_empid: Optional[str]
    ticket_id: Optional[str]
    status: Optional[str]
    ticket_details: Optional[dict]
    user_response: Optional[str]
    ti_cr_status: Optional[str]
    requestor_name: str
    requestor_department: str
    issue_category: str
    ticket_description: str
    duplicate_found: bool
    existing_ticket_id: str
    ticket_status: str
    ticket_response: str
    resolution_status: str

import os
import sys
import warnings
from src.utils.config_loader import load_config
from src.utils.model_loader import load_llm
from src.agent.agent import ITSupportAgent


from langgraph.graph import StateGraph
from langgraph.graph import START
from langgraph.graph import END
from src.states.state_schema import GraphState
from langchain_core.messages import SystemMessage, HumanMessage, ToolMessage, AIMessage
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import interrupt
from src.tools.all_tools import create_ticket

from src.tools.all_tools import TOOLS, TOOL_REGISTRY

warnings.filterwarnings("ignore")
PROJECT_ROOT = os.path.abspath("..")
if PROJECT_ROOT not in sys.path:
    sys.path.append(PROJECT_ROOT)
print("Project Root Added Successfully")
print(PROJECT_ROOT)

#config = load_config()
#llm = load_llm()

from src.tools.all_tools import TOOLS, TOOL_REGISTRY

#llm_with_tools = llm.bind_tools(TOOLS)



def decision_node(state: GraphState, agent):

    print("\n--- Decision Node Executed ---")

    # Pass current state and conversational memory to the agent
    intent = agent.decide_intent(state)

    print("Agent Intent:", intent)

    # Return intent for LangGraph conditional routing
    return {
        "next_step": intent
    }


print("Decision Node Created Successfully")

    

def research_node(state: GraphState, agent):

    print("\n--- Knowledge Search Node Executed ---")

    system_message = SystemMessage(
        content="""You are an IT Support Assistant.

        Use the available knowledge_search tool to find relevant
        information from the organization's IT knowledge base.

        Answer the user using the retrieved information.
        Do not invent troubleshooting steps.

        Use previous conversation messages to understand
        the current user's request."""
    )

    # ==========================================
    # CONVERSATIONAL MEMORY
    # ==========================================

    conversation = list(state.get("messages", []))

    # Add current query only if it is not already in history
    current_query = str(state.get("user_query") or "").strip()

    if not conversation or getattr(
        conversation[-1], "content", ""
    ) != current_query:

        conversation.append(
            HumanMessage(content=current_query)
        )

    messages = [system_message] + conversation

    # Store only newly generated messages
    new_messages = []

    # ==========================================
    # AGENT TOOL SELECTION
    # ==========================================

    response = agent.invoke_with_tools(messages)

    if response.tool_calls:

        messages.append(response)
        new_messages.append(response)

        # ==========================================
        # TOOL EXECUTION
        # ==========================================

        for tool_call in response.tool_calls:

            tool_name = tool_call["name"]
            tool_args = tool_call["args"]

            print("Tool selected:", tool_name)
            print("Tool arguments:", tool_args)

            if tool_name != "knowledge_search":
                raise ValueError(
                f"Unexpected tool selected in research node: {tool_name}"
            )

            selected_tool = TOOL_REGISTRY["knowledge_search"]

            if selected_tool is None:
                raise ValueError(
                    f"Tool not registered: {tool_name}"
                )

            tool_result = selected_tool.invoke(tool_args)

            print("\n--- TOOL RESULT ---")
            print(repr(tool_result))

            tool_message = ToolMessage(
                content=str(tool_result),
                tool_call_id=tool_call["id"]
            )

            messages.append(tool_message)
            new_messages.append(tool_message)

        # ==========================================
        # FINAL RESPONSE GENERATION
        # ==========================================

        final_response = agent.invoke(messages)

        print("\n--- FINAL RESPONSE ---")
        print(repr(final_response.content))

        new_messages.append(final_response)

        return {
            "solution_notes": final_response.content,
            "messages": new_messages
        }

    # ==========================================
    # NO TOOL REQUIRED
    # ==========================================

    print("No tool selected by agent.")

    return {
        "solution_notes": response.content,
        "messages": [response]
    }


def ticket_lookup_node(state: GraphState, agent):

    print("\n--- Ticket Lookup Node Executed ---")

    employee_id = str(
        state.get("requestor_empid") or ""
    ).strip()

    # Validate Employee ID
    if not employee_id:

        return {
            "ticket_response": (
                "Please provide your Employee ID to retrieve your tickets."
            )
        }

    system_message = SystemMessage(
        content="""You are an IT Support Ticket Lookup Assistant.

        Use the available ticket_lookup tool to retrieve
        existing ticket information.

        Use the employee ID provided in the current application state.

        Return the retrieved ticket information clearly.

        Do not invent ticket details.
        Do not assume ticket status.
        Use previous conversation messages for context."""
    )

    # ==========================================
    # CONVERSATIONAL MEMORY
    # ==========================================

    conversation = list(state.get("messages", []))

    current_query = str(state.get("user_query") or "").strip()

    # Add current query only if it is not already in history
    if not conversation or getattr(
        conversation[-1], "content", ""
    ) != current_query:

        conversation.append(
            HumanMessage(content=current_query)
        )

    messages = [system_message] + conversation

    # Store newly generated messages
    new_messages = []

    # ==========================================
    # AGENT TOOL SELECTION
    # ==========================================

    response = agent.invoke_with_tools(messages)

    if response.tool_calls:

        messages.append(response)
        new_messages.append(response)

        # ==========================================
        # TOOL EXECUTION
        # ==========================================

        for tool_call in response.tool_calls:

            tool_name = tool_call["name"]
            tool_args = dict(tool_call["args"])

            print("Tool selected:", tool_name)
            print("Tool arguments:", tool_args)

            # Only allow ticket lookup in this node
            if tool_name != "ticket_lookup":
                raise ValueError(
                    f"Unexpected tool selected: {tool_name}"
                )

            selected_tool = TOOL_REGISTRY.get("ticket_lookup")

            if selected_tool is None:
                raise ValueError(
                    f"Tool not registered: {tool_name}"
                )

            # Use the Employee ID from GraphState,
            # not an ID independently generated by the LLM.
            tool_args["requestor_empid"] = employee_id

            # Execute ticket lookup
            tool_result = selected_tool.invoke(tool_args)

            print("\n--- TICKET LOOKUP RESULT ---")
            print(repr(tool_result))

            tool_message = ToolMessage(
                content=str(tool_result),
                tool_call_id=tool_call["id"]
            )

            messages.append(tool_message)
            new_messages.append(tool_message)

        # ==========================================
        # FINAL RESPONSE GENERATION
        # ==========================================

        final_response = agent.invoke(messages)

        print("\n--- FINAL TICKET RESPONSE ---")
        print(repr(final_response.content))

        new_messages.append(final_response)

        return {
            "ticket_response": final_response.content,
            "messages": new_messages
        }

    # ==========================================
    # NO TOOL SELECTED
    # ==========================================

    return {
        "ticket_response": response.content,
        "messages": [response]
    }


def route_decision(state: GraphState):
    return state["next_step"]
print("Routing Function Created Successfully")


def resolution_node(state: GraphState, agent):

    print("\n--- Resolution Node Executed ---")

    # Define the resolution prompt
    resolution_prompt = (
        "Was your issue resolved with the suggested solution? (yes/no)"
    )

    # Wait for user's response
    user_response = interrupt({
        "type": "resolution_confirmation",
        "message": resolution_prompt
    })

    # ==========================================
    # CONVERSATIONAL MEMORY
    # ==========================================

    messages = [
        SystemMessage(
            content="""You are an IT Support Resolution Classifier.

            Classify the user's latest response into exactly
            one of these categories:

            1. resolved
            2. unresolved
            3. clarification

            Rules:
            - resolved: User confirms the issue is fixed.
            - unresolved: User confirms the issue is still not fixed.
            - clarification: User is uncertain or gives an ambiguous response.

            Return ONLY the category name.
            """
        )
    ]

    # Retrieve previous conversation
    messages.extend(state.get("messages", []))

    # Include resolution question and user response
    messages.append(
        AIMessage(content=resolution_prompt)
    )

    messages.append(
        HumanMessage(content=str(user_response))
    )

    # Agent classifies resolution
    response = agent.invoke(messages)

    result = str(response.content).strip().lower()

    print("Resolution Classification:", result)

    if result == "resolved":
        next_step = "resolved"

    elif result == "unresolved":
        next_step = "unresolved"

    else:
        next_step = "clarification"

    # Save new conversation messages
    new_messages = [
        AIMessage(content=resolution_prompt),
        HumanMessage(content=str(user_response))
    ]

    return {
        "next_step": next_step,
        "resolution_status": str(user_response).strip().lower(),
        "messages": new_messages
    }


    
def resolution_decision(state: GraphState):
    return state["next_step"]

print("Resolution Decision Function Created Successfully")



def create_ticket_node(state: GraphState):

    print("\n--- Create Ticket Node Executed ---")

    employee_id = str(
        state.get("requestor_empid") or "").strip()

    description = str(state.get("ticket_description") or state.get("user_query")  or "").strip()

    # Validate required information
    if not employee_id:
        return {
            "ticket_response": "Please provide your Employee ID."
        }

    if not description:
        return {
            "ticket_response": "Ticket description cannot be empty."
        }

    print("Employee ID:", employee_id)
    print("Ticket Description:", description)


    # ASK FOR USER APPROVAL


    approval_prompt = (
        "Would you like me to create a support ticket?\n\n"
        f"Issue: {description}\n\n"
        "Please answer yes or no."
    )

    approval = interrupt({
        "type": "ticket_creation_confirmation",
        "message": approval_prompt
    })

    approval = str(approval).strip().lower()

    # Store approval conversation
    new_messages = [
        AIMessage(content=approval_prompt),
        HumanMessage(content=approval)
    ]

    # CHECK USER APPROVAL
    if approval not in ["yes", "y"]:

        response = (
            "Ticket creation cancelled. "
            "No new ticket was created."
        )

        new_messages.append(AIMessage(content=response))

        return {
            "ticket_response": response,
            "messages": new_messages
        }


    # EXECUTE TICKET CREATION TOOL
    selected_tool = TOOL_REGISTRY["create_ticket"]

    tool_args = {
        "requestor_empid": employee_id,
        "description": description
    }

    print("Tool Arguments:", tool_args)

    tool_result = selected_tool.invoke(tool_args)

    print("Ticket Creation Result:", tool_result)

    response = str(tool_result)

    new_messages.append(AIMessage(content=response))

    return {
        "ticket_response": response,
        "messages": new_messages
    }

def direct_response_node(state: GraphState, agent):

    print("\n--- Direct Response Node Executed ---")

    messages = [
        SystemMessage(
            content="""You are a friendly IT Support Assistant.

            Respond naturally to greetings, thanks and general
            conversational messages.

            Do not invoke tools.
            Do not invent employee or ticket information.
            Keep responses helpful and concise.

            Use previous conversation messages for context."""
        )
    ]

    # Retrieve conversational memory
    conversation = list(state.get("messages", []))

    # Add current query if it is not already in history
    current_query = str(state.get("user_query") or "").strip()

    if not conversation or getattr(
        conversation[-1], "content", ""
    ) != current_query:

        conversation.append(
            HumanMessage(content=current_query)
        )

    messages.extend(conversation)

    # Agent generates a response without tool calling
    response = agent.invoke(messages)

    print("Direct Response:", response.content)

    return {
        "solution_notes": response.content,
        "messages": [response]
    }

def ask_clarification_node(state: GraphState, agent):

    print("\n--- Ask Clarification Node Executed ---")

    messages = [
        SystemMessage(
            content="""You are an IT Support Assistant.

            The user's intention is unclear.

            Ask one short, relevant question to understand
            what the user needs.

            Examples:
            - Are you looking for IT troubleshooting guidance?
            - Would you like to check an existing support ticket?
            - Would you like to create a new support ticket?

            Do not invoke tools.
            Do not assume the user's intention.

            Use previous conversation messages for context."""
        )
    ]

    # Retrieve conversational memory
    conversation = list(state.get("messages", []))

    current_query = str(state.get("user_query") or "").strip()

    if not conversation or getattr(
        conversation[-1], "content", ""
    ) != current_query:

        conversation.append(
            HumanMessage(content=current_query)
        )

    messages.extend(conversation)

    # Agent generates clarification question
    response = agent.invoke(messages)

    print("Clarification Response:", response.content)

    return {
        "solution_notes": response.content,
        "messages": [response]
    }


def build_graph(provider=None):

    llm = load_llm(provider)

    agent = ITSupportAgent(
        llm=llm,
        tools=TOOLS
    )

    builder = StateGraph(GraphState)

    # Connect selected LLM to existing nodes
    def decision_wrapper(state):
        return decision_node(state,agent)

    def research_wrapper(state):
        return research_node(state, agent)

    def ticket_lookup_wrapper(state):
        return ticket_lookup_node(state,agent)

    def resolution_wrapper(state):
        return resolution_node(state, agent)
    
    def direct_response_wrapper(state):
        return direct_response_node(state, agent)

    def ask_clarification_wrapper(state):
        return ask_clarification_node(state, agent)

    # Register nodes
    builder.add_node("decision_node", decision_wrapper)
    builder.add_node("research_node", research_wrapper)
    builder.add_node("ticket_lookup", ticket_lookup_wrapper)
    builder.add_node("resolution_node", resolution_wrapper)
    builder.add_node("create_ticket", create_ticket_node)
    builder.add_node("direct_response", direct_response_wrapper)
    builder.add_node("ask_clarification", ask_clarification_wrapper)

    # Starting point
    builder.add_edge(START, "decision_node")

    # Initial routing
    builder.add_conditional_edges(
        "decision_node",
        route_decision,
        {
            "knowledge_search": "research_node",
            "ticket_lookup": "ticket_lookup",
            "ticket_creation": "create_ticket",
            "direct_response": "direct_response",
            "ask_clarification": "ask_clarification"
        }
    )

    # Knowledge search and ticket lookup
    builder.add_edge("research_node", "resolution_node")
    builder.add_edge("ticket_lookup", END)
    builder.add_edge("direct_response", END)
    builder.add_edge("ask_clarification", END)

    # Resolution routing
    builder.add_conditional_edges(
        "resolution_node",
        resolution_decision,
        {
            "resolved": END,
            "unresolved": "create_ticket",
            "clarification": END
        }
    )

    builder.add_edge("create_ticket", END)

    # Checkpointing
    checkpointer = InMemorySaver()

    # Compile and return graph
    graph = builder.compile(checkpointer=checkpointer)

    print("Graph Compiled Successfully")

    return graph
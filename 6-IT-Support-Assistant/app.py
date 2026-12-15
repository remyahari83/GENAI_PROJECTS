
import streamlit as st
import uuid

from langgraph.types import Command
from langchain_core.messages import HumanMessage

from src.graph.graph import build_graph
from src.guardrails.guardrail import (
    validate_user_input,
    validate_interrupt_input
)


# ==========================================
# PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="IT Support Assistant",
    page_icon="💻",
    layout="wide"
)

st.title("💻 IT Support Assistant - NovaTech Solutions")
st.caption("AI-powered IT Helpdesk using LangGraph and RAG")


# ==========================================
# GRAPH LOADER
# ==========================================

@st.cache_resource
def get_graph(provider):
    return build_graph(provider)


# ==========================================
# SESSION STATE INITIALIZATION
# ==========================================

if "thread_id" not in st.session_state:
    st.session_state.thread_id = str(uuid.uuid4())

if "chat_history" not in st.session_state:
    st.session_state.chat_history = []

if "pending_interrupt" not in st.session_state:
    st.session_state.pending_interrupt = False

if "pending_interrupt_type" not in st.session_state:
    st.session_state.pending_interrupt_type = ""

if "interrupt_prompt" not in st.session_state:
    st.session_state.interrupt_prompt = ""

if "employee_id" not in st.session_state:
    st.session_state.employee_id = ""

if "last_provider" not in st.session_state:
    st.session_state.last_provider = "openai"


# ==========================================
# SIDEBAR
# ==========================================

st.sidebar.header("Settings")

provider = st.sidebar.selectbox(
    "Choose LLM Provider",
    ["openai", "gemini"]
)

employee_id = st.sidebar.text_input(
    "Employee ID",
    value=st.session_state.employee_id
)


if provider != st.session_state.last_provider:

    st.session_state.last_provider = provider
    st.session_state.thread_id = str(uuid.uuid4())
    st.session_state.chat_history = []
    st.session_state.pending_interrupt = False
    st.session_state.pending_interrupt_type = ""
    st.session_state.interrupt_prompt = ""

    st.rerun()


if st.sidebar.button("New Conversation"):

    st.session_state.thread_id = str(uuid.uuid4())
    st.session_state.chat_history = []
    st.session_state.pending_interrupt = False
    st.session_state.pending_interrupt_type = ""
    st.session_state.interrupt_prompt = ""

    st.rerun()


# ==========================================
# GRAPH
# ==========================================

graph = get_graph(provider)


# ==========================================
# DISPLAY CHAT HISTORY
# ==========================================

for message in st.session_state.chat_history:

    with st.chat_message(message["role"]):
        st.markdown(message["content"])


# ==========================================
# PROCESS GRAPH RESULT
# ==========================================

def process_result(result):

    # ======================================
    # HANDLE GRAPH INTERRUPT
    # ======================================

    if result.get("__interrupt__"):

        interrupt_data = result["__interrupt__"][0]

        interrupt_value = interrupt_data.value

        # Identify interrupt type
        if isinstance(interrupt_value, dict):

            interrupt_type = interrupt_value.get(
                "type", "general"
            )

            prompt = interrupt_value.get(
                "message", "Please provide your response."
            )

        else:

            
            prompt = str(interrupt_value)

            if "resolved" in prompt.lower():
                interrupt_type = "resolution_confirmation"
            else:
                interrupt_type = "ticket_creation_confirmation"

        st.session_state.pending_interrupt = True
        st.session_state.pending_interrupt_type = interrupt_type
        st.session_state.interrupt_prompt = prompt

        # Display troubleshooting solution only when asking about solution
        
        if interrupt_type == "resolution_confirmation":

            solution = result.get("solution_notes", "")

            if solution:
                st.session_state.chat_history.append({
                    "role": "assistant",
                    "content": solution
                })

        # Display interrupt question
        st.session_state.chat_history.append({
            "role": "assistant",
            "content": prompt
        })

        st.rerun()

    # ======================================
    # HANDLE NORMAL GRAPH COMPLETION
    # ======================================

    else:

        st.session_state.pending_interrupt = False
        st.session_state.pending_interrupt_type = ""
        st.session_state.interrupt_prompt = ""

        next_step = result.get("next_step")

        if next_step == "resolved":

            response = (
                "Great! Glad to hear your issue is resolved. "
                "You can describe another IT issue whenever you need help."
            )

        elif next_step == "clarification":

            response = (
                "I couldn't determine whether the issue is resolved. "
                "Please answer yes or no."
            )

        else:

            response = (
                result.get("ticket_response")
                or result.get("solution_notes")
                or result.get("final_response")
                or result.get("knowledge_answer")
                or "I could not generate a response."
            )

        st.session_state.chat_history.append({
            "role": "assistant",
            "content": str(response)
        })

        st.rerun()


# ==========================================
# CHAT INPUT
# ==========================================

query = st.chat_input("Describe your IT issue or ask a question")


if query:

    normalized_query = query.strip().lower()

    # ======================================
    # HANDLE EXIT
    # ======================================

    if normalized_query in ["exit", "quit", "bye", "goodbye"]:

        st.session_state.chat_history.append({
            "role": "user",
            "content": query
        })

        st.session_state.chat_history.append({
            "role": "assistant",
            "content": (
                "Conversation ended. "
                "You can start a new conversation anytime."
            )
        })

        st.session_state.thread_id = str(uuid.uuid4())
        st.session_state.pending_interrupt = False
        st.session_state.pending_interrupt_type = ""
        st.session_state.interrupt_prompt = ""

        st.rerun()

    # ======================================
    # PREPARE GRAPH CONFIG
    # ======================================

    config = {
        "configurable": {
            "thread_id": st.session_state.thread_id
        }
    }

    try:

        with st.spinner("Assistant is working..."):

            # ==================================
            # RESUME PENDING INTERRUPT
            # ==================================

            if st.session_state.pending_interrupt:

                query, errors = validate_interrupt_input(query)

                if errors:

                    for error in errors:
                        st.warning(error)

                    st.stop()

                st.session_state.chat_history.append({
                    "role": "user",
                    "content": query
                })

                result = graph.invoke(
                    Command(resume=query),
                    config=config
                )

            # ==================================
            # START NEW GRAPH EXECUTION
            # ==================================

            else:

                query, employee_id, errors = validate_user_input(
                    query,
                    employee_id
                )

                if errors:

                    for error in errors:
                        st.warning(error)

                    st.stop()

                st.session_state.employee_id = employee_id

                st.session_state.chat_history.append({
                    "role": "user",
                    "content": query
                })

                initial_state = {

                    "user_query": query,

                    "ticket_description": query,

                    "keywords": [],

                    "requestor_empid": employee_id or None,

                    "next_step": "",

                    "ticket_response": "",

                    "solution_notes": "",

                    "resolution_status": "",

                    "messages": [
                        HumanMessage(content=query)
                    ]
                }

                result = graph.invoke(
                    initial_state,
                    config=config
                )

            # ==================================
            # PROCESS RESULT
            # ==================================

            process_result(result)

    except Exception as e:

        st.error(f"An error occurred: {str(e)}")

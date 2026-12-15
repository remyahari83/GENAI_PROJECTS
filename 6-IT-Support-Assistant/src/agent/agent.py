
from langchain_core.messages import SystemMessage, HumanMessage


class ITSupportAgent:

    VALID_INTENTS = {
        "knowledge_search",
        "ticket_lookup",
        "ticket_creation",
        "direct_response",
        "ask_clarification"
    }

    def __init__(self, llm, tools):

        self.llm = llm

        # Bind available tools to the LLM
        self.llm_with_tools = llm.bind_tools(tools)

    # ==========================================
    # INTENT CLASSIFICATION
    # ==========================================

    def decide_intent(self, state):

        print("\n--- Agent Intent Classification ---")

        system_message = SystemMessage(
            content="""You are an Intent Classification Agent
            for an IT Support Assistant.

            Classify the user's request into exactly one
            of these categories:

            1. knowledge_search
            2. ticket_lookup
            3. ticket_creation
            4. direct_response
            5. ask_clarification

            Rules:

            knowledge_search:
            User needs IT troubleshooting or guidance.

            ticket_lookup:
            User wants to retrieve existing ticket information.

            ticket_creation:
            User explicitly wants to create a new support ticket.

            direct_response:
            Greetings, thanks and general conversation that
            does not require a tool.

            ask_clarification:
            The user's intention is unclear.

            Use previous conversation messages for context.

            Return ONLY the category name.
            """
        )

        # ==========================================
        # CONVERSATIONAL MEMORY
        # ==========================================

        conversation = list(state.get("messages", []))

        current_query = str(
            state.get("user_query") or ""
        ).strip()

        # Add current query only if not already present
        if (
            not conversation
            or not isinstance(conversation[-1], HumanMessage)
            or conversation[-1].content != current_query
        ):

            conversation.append(
                HumanMessage(content=current_query)
            )

        messages = [system_message] + conversation

        # ==========================================
        # INTENT CLASSIFICATION
        # ==========================================

        response = self.llm.invoke(messages)

        intent = str(response.content).strip().lower()

        if intent not in self.VALID_INTENTS:

            print("Unknown intent:", intent)

            intent = "ask_clarification"

        print("Agent Intent:", intent)

        return intent

    # ==========================================
    # NORMAL LLM INVOCATION
    # ==========================================

    def invoke(self, messages):

        return self.llm.invoke(messages)

    # ==========================================
    # TOOL-CALLING LLM INVOCATION
    # ==========================================

    def invoke_with_tools(self, messages):

        return self.llm_with_tools.invoke(messages)
from pathlib import Path
import json
import yaml
import pandas as pd
import re
from difflib import SequenceMatcher

from dotenv import load_dotenv
from langchain_core.tools import tool
from langchain_openai import ChatOpenAI
from langchain_google_genai import ChatGoogleGenerativeAI

from src.utils.hybrid_retriever import HybridRetriever
from src.utils.loader import load_and_chunk_docs


load_dotenv()


# -------------------------------------------------
# 1. Knowledge Search Tool
# -------------------------------------------------

def create_knowledge_search_tool():

    project_root = Path(__file__).resolve().parents[2]
    config_path = project_root / "config" / "config.yaml"

    # Load configuration
    with open(config_path, "r", encoding="utf-8") as file:
        config = yaml.safe_load(file)

    # Load knowledge documents
    docs_path = project_root / "src" /"services" / "data" / "raw" / "knowledge_search_docs"

    if not docs_path.exists():
        raise FileNotFoundError(
            f"Knowledge documents folder not found: {docs_path}"
        )

    chunks = load_and_chunk_docs(str(docs_path))

    print(f"Knowledge Search: Loaded {len(chunks)} chunks")

    # Initialize hybrid retriever
    hybrid_retriever = HybridRetriever(chunks)

    # Initialize LLM
    provider = config["llm"]["provider"]
    temperature = config["llm"]["temperature"]

    if provider == "openai":
        llm = ChatOpenAI(
            model=config["llm"]["model_openai"],
            temperature=temperature
        )

    elif provider == "gemini":
        llm = ChatGoogleGenerativeAI(
            model=config["llm"]["model_gemini"],
            temperature=temperature
        )

    else:
        raise ValueError("Provider must be openai or gemini")

    top_k = max(config["retrieval"]["top_k"], 1)

    # Define LangChain tool
    @tool
    def knowledge_search(keywords: list[str], user_query: str) -> str:
        """
        Search the organization's IT knowledge base for
        VPN, MFA, email and laptop troubleshooting information.
        """

        query = user_query + " " + " ".join(keywords)

        print("\n--- Knowledge Search Tool Executed ---")
        print("Search Query:", query)

        retrieved = hybrid_retriever.retrieve(
            query,
            top_k=top_k
        )

        print("Retrieved Documents:", len(retrieved))

        if not retrieved:
            return "No relevant information found."

        if hasattr(retrieved[0], "page_content"):
            documents = retrieved
        else:
            documents = [doc for doc, score in retrieved]

        print("\nRetrieved Document Content:")

        for i, doc in enumerate(documents):
            print(f"\nDocument {i + 1}:")
            print(doc.page_content[:500])

        context = "\n\n---\n\n".join(
            doc.page_content.strip() for doc in documents
        )[:3000]

        if not context.strip():
            return "Retrieved documents contain no usable content."

        prompt = [
            (
                "system",
                "You are an IT support assistant. "
                "Answer the user's question using only the supplied "
                "knowledge base context. "
                "Provide clear troubleshooting steps. "
                "Do not invent information. "
                "If the answer is unavailable, say so clearly."
            ),
            (
                "human",
                f"Knowledge Base Context:\n{context}\n\n"
                f"User Question: {user_query}"
            )
        ]

        response = llm.invoke(prompt)

        print("\nLLM Knowledge Search Response:")
        print(repr(response.content))

        answer = response.content

        if not answer or not answer.strip():
            return "No answer could be generated."

        return answer.strip()

    # Return the decorated LangChain tool
    return knowledge_search

# Initialize Knowledge Search tool
knowledge_search = create_knowledge_search_tool()

# -------------------------------------------------
# 2. Ticket Lookup Tool
# -------------------------------------------------

@tool
def ticket_lookup(requestor_empid: str) -> str:
    """
    Retrieve existing IT support tickets for an employee
    using their employee ID.
    """

    project_root = Path(__file__).resolve().parents[2]

    ticket_database = (
        project_root / "data" / "Ticket" / "Ticket_Database.csv"
    )

    if not ticket_database.exists():
        raise FileNotFoundError(
            f"Ticket database not found: {ticket_database}"
        )

    df = pd.read_csv(ticket_database)

    result = df[
        df["requestor_empid"].astype(str).str.strip()
        == requestor_empid.strip()
    ]

    if result.empty:
        return "No tickets found for the specified employee."

    # Convert DataFrame into JSON string
    return result.to_json(orient="records", indent=2)
#---------------------------------------------------
#3. Create Ticket Tool
#------------------------------------------------------
@tool
def create_ticket(requestor_empid: str, description: str) -> str:
    """
    Create IT support tickets after checking for similar
    active tickets belonging to the same employee.
    """

    project_root = Path(__file__).resolve().parents[2]

    ticket_database = (
        project_root / "data" / "Ticket" / "Ticket_Database.csv"
    )

    emp_database = (
        project_root / "data" / "Ticket" / "Emp_Database.csv"
    )

    if not ticket_database.exists():
        raise FileNotFoundError(
            f"Ticket database not found: {ticket_database}"
        )

    if not emp_database.exists():
        raise FileNotFoundError(
            f"Employee database not found: {emp_database}"
        )

    requestor_empid = str(requestor_empid or "").strip()
    description = str(description or "").strip()

    if not requestor_empid:
        return "Employee ID cannot be empty."

    if not description:
        return "Ticket description cannot be empty."

    print("\n--- TICKET CREATION ---")
    print("Database:", ticket_database)
    print("Employee ID:", requestor_empid)
    print("Description:", description)

    # Read databases as strings to preserve employee and ticket IDs
    df = pd.read_csv(
        ticket_database,
        dtype={"ticketid": str, "requestor_empid": str}
    )

    emp_df = pd.read_csv(
        emp_database,
        dtype={"empid": str}
    )


    # 1. EMPLOYEE LOOKUP

    def normalize_empid(value):

        value = str(value).strip()

        if value.endswith(".0"):
            value = value[:-2]

        return value.lower()

    employee = emp_df[
        emp_df["empid"].apply(normalize_empid)
        == normalize_empid(requestor_empid)
    ]

    if employee.empty:
        return "Invalid Employee ID."

    requestor_name = str(
        employee.iloc[0]["employee_name"]
    ).strip()


    # 2. IDENTIFY ISSUE CATEGORY


    words = set(
        re.findall(r"[a-z0-9_]+", description.lower())
    )

    category_keywords = {
        "Email": [
            "email", "sent", "receive", "mail",
            "inbox", "outbox"
        ],

        "Laptop": [
            "laptop", "desktop", "system", "computer"
        ],

        "MFA": [
            "mfa", "second_factor", "authentication",
            "otp", "token"
        ],

        "VPN": [
            "vpn", "client", "connection",
            "network", "connectivity"
        ]
    }

    issue_category = "Uncategorized"

    for category, keywords in category_keywords.items():

        if any(word in keywords for word in words):
            issue_category = category
            break

    print("Detected Category:", issue_category)

    # 3. CHECK DUPLICATE TICKETS


    def normalize_text(value):

        if pd.isna(value):
            return ""

        return " ".join(
            re.findall(r"[a-z0-9]+", str(value).lower())
        )

    normalized_description = normalize_text(description)

    new_tokens = set(normalized_description.split())

    # Match tickets belonging to the same employee
    result = df[
        df["requestor_empid"].apply(normalize_empid)
        == normalize_empid(requestor_empid)
    ]

    # Find active tickets
    active_tickets = result[
        result["status"].astype(str).str.strip().str.lower()
        .isin(["open", "pending", "in progress"])
    ]

    # Find tickets belonging to the same category
    candidates = active_tickets[
        active_tickets["issue_category"].astype(str).str.strip().str.lower()
        == issue_category.lower()
    ]

    print("\n--- DUPLICATE CHECK ---")
    print("Employee ID:", requestor_empid)
    print("Issue Category:", issue_category)
    print("Active Tickets:", len(active_tickets))
    print("Same Category Candidates:", len(candidates))

    duplicate_ticket = None

    # Compare descriptions of existing active tickets
    for _, existing_ticket in candidates.iterrows():

        existing_description = normalize_text(
            existing_ticket["description"]
        )

        existing_tokens = set(
            existing_description.split()
        )

        # Exact description match
        if normalized_description == existing_description:
            duplicate_ticket = existing_ticket
            break

        # Sequence similarity
        similarity = SequenceMatcher(
            None,
            normalized_description,
            existing_description
        ).ratio()

        # Keyword overlap similarity
        union = new_tokens | existing_tokens

        jaccard_similarity = (
            len(new_tokens & existing_tokens) / len(union)
            if union else 0
        )

        print("\nExisting Ticket:", existing_ticket["ticketid"])
        print("Existing Description:", existing_description)
        print("Sequence Similarity:", round(similarity, 2))
        print("Keyword Similarity:", round(jaccard_similarity, 2))

        # Detect similar issues
        if similarity >= 0.72 or jaccard_similarity >= 0.65:

            duplicate_ticket = existing_ticket
            break

    # Return existing ticket details if duplicate found
    if duplicate_ticket is not None:

        print("\nDuplicate Ticket Found!")

        return (
            "A similar active ticket already exists. "
            "No new ticket was created.\n\n"
            f"Ticket ID: {duplicate_ticket['ticketid']}\n"
            f"Requestor: {requestor_name}\n"
            f"Category: {duplicate_ticket['issue_category']}\n"
            f"Description: {duplicate_ticket['description']}\n"
            f"Status: {duplicate_ticket['status']}\n"
            f"Priority: {duplicate_ticket['Priority']}\n"
            f"Assignee: {duplicate_ticket['Assignee']}"
        )

    print("\nNo matching active duplicate found.")
    print("Proceeding with ticket creation.")

    # ==========================================
    # 4. GENERATE NEXT TICKET ID
    # ==========================================

    if df.empty:
        next_number = 1

    else:

        numbers = pd.to_numeric(
            df["ticketid"].astype(str).str.extract(r"(\d+)$")[0],
            errors="coerce"
        )

        next_number = (
            int(numbers.max()) + 1
            if numbers.notna().any()
            else 1
        )

    ticket_id = f"SA{next_number:05d}"

    source = "jira"

    # ==========================================
    # 5. PREPARE NEW TICKET
    # ==========================================

    new_ticket = pd.DataFrame({
        "ticketid": [ticket_id],
        "requestor_name": [requestor_name],
        "requestor_empid": [requestor_empid],
        "source": [source],
        "issue_category": [issue_category],
        "description": [description],
        "status": ["Open"],
        "Priority": ["Medium"],
        "Assignee": ["Unassigned"],
    })

    # ==========================================
    # 6. SAVE TO CSV
    # ==========================================

    new_ticket.to_csv(
        ticket_database,
        mode="a",
        header=False,
        index=False
    )

    # ==========================================
    # 7. VERIFY TICKET INSERTION
    # ==========================================

    updated_df = pd.read_csv(
        ticket_database,
        dtype={"ticketid": str}
    )

    saved_ticket = updated_df[
        updated_df["ticketid"].astype(str) == ticket_id
    ]

    if not saved_ticket.empty:

        return (
            f"Ticket {ticket_id} created successfully "
            f"for {requestor_name}.\n"
            f"Category: {issue_category}\n"
            f"Description: {description}\n"
            f"Status: Open\n"
            f"Priority: Medium"
        )

    return "Ticket creation failed."


# -------------------------------------------------
# 3. Tool Registry
# -------------------------------------------------

# -------------------------------------------------
# 3. Tool Registry
# -------------------------------------------------

# Tools available to the LLM
TOOLS = [
    knowledge_search,
    ticket_lookup
]

# All tools available to Python / LangGraph nodes
TOOL_REGISTRY = {
    knowledge_search.name: knowledge_search,
    ticket_lookup.name: ticket_lookup,
    create_ticket.name: create_ticket
}

print("LLM Tools:", [tool.name for tool in TOOLS])
print("All Registered Tools:", list(TOOL_REGISTRY.keys()))




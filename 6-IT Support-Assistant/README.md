# AI OPERATIONS ASSISTANT USING AGENTIC AI:

# PROBLEM STATEMENT: 
Build a Basic AI Conversational Assistant that can understand the intent of the employees query.
Calls the right kind of tools invoked by Agent as well as langgraph nodes in the Workflow. 
There should be atleast three tools - 
1. knowledge search that will provide support resolution information from the fictional company's documents. 
2. Ticket lookup to search if the user has raised similiar tickets that is not resolved yet. 
3. Create ticket for the user after getting details like employee id, issue category and issue description.

The Agent should understand the intent from users query, decide which tool to use, pass the appropriate arguements, get the response.  
Through langraph create nodes, edges, state, conditional routing, final response generation. Also workflow should retain the required through out as well as the State. 

Safety and validation should be carried out for the users query. Duplicate ticket check should be done before ticket creation. 

## Solution Overview

Langraph / Agent:
AI Operations support assistent recieves the users query and decision node (decision_node) will invoke the Agent (agent.py) which performs the intelligent query understanding. Agent classifies the intent of users query into 5 categories which are [knowledge_search, ticket_lookup, ticket_creation, direct_response, ask_clarification]. Agent requests the llm to classify and is passed a prompt. 

From decision_node, the workflow will undergo conditional routing to various other nodes based on the next_step which is determined by the classification intent. 

Research_node - Uses Hybrid RAG approach, combining semantic search(FAISS) and key word(BM25) retrieval to find relevant solution from the fictional companys IT support documentation. 

ticket_lookup - It retrieves existing ticket information from the ticketing database which is a csv file(Ticket_Database.csv) and looking up employee information from Emp_Database. 

Create_ticket - Checks for existing tickets for the employee with the same issue category. If present, then print a message regarding duplicate. If there are no duplicates, it will raise a ticket. It will be based on the users consent from streamlit gui. 

direct_response - This node is not to invoke tools nor process anything, this is for general conversational response. 

ask_clarification - This node is also not for invoking tools. It is to understand the users intent if first query was unclear. 

resolution_node - This node is basically to route the users intent to create a ticket if not satisfied with knowledge_search. 

## Graph State
The LangGraph State maintains the following fields:

- `messages`: Annotated[List[AnyMessage], add_messages]
- `user_query`: str
- `keywords`: List[str]
- `solution_notes`: str
- `summary`: str
- `next_step`: str
- `review_feedback`: str
- `iteration_count`: int
- `requestor_empid`: Optional[str]
- `ticket_id`: Optional[str]
- `status`: Optional[str]
- `ticket_details`: Optional[dict]
- `user_response`: Optional[str]
- `ti_cr_status`: Optional[str]
- `requestor_name`: str
- `requestor_department`: str
- `issue_category`: str
- `ticket_description`: str
- `duplicate_found`: bool
- `existing_ticket_id`: str
- `ticket_status`: str
- `ticket_response`: str
- `resolution_status`: str

Input Validation(Guardrail): The user query , empid and response after interrupt are validated by functions in guardrail.py. 
The user query is checked for length that should less than 2000 and invalid characters. If not error is printed. Empid is checked for length and invalidated for length less than 4 and greater than ten. This validation is performed at Gui end one for user query (validate_user_input) and another for interrupt response(validate_user_interrupt_input). No other guardrails put at present that were necessary.

Memory / State:
Thre Langgraph holds memory through the message field of Graphstate. IT can hold system,Human,AI and tool message.Every graph node gets the state[message] and creates prompt by combining with conversational history and passes to the llm as input.  User response is checked for duplicacy before adding to memory. Newly generated messages are returned to graph state. In the create_ticket_node,langgraphs interrupt pauses the execution and asks for input from user and proceeds only with the users consent.  AI message prompt is added to the message which asks for consent like "Would you like me to create a ticket for you" and users consent is stored in message memory. In memorysaver is configured as the graphs checkpointer. It preservs graphstate across interactions associated with same thread id. It supports interrupted workflows and maintaining conversational context. 

User Interface:
Gui is compatible for two llms - Open AI and Gemini. Buildgraph invokes all the other nodes' wrapper and builds the workflow after it recieves the input from streamlit gui for the type of provider (openai, gemini). 

1. The user selects the llm and employee id. Also employee submits issue. The initial state with employee id, query and humanmessage is sent to Langgraph.

2. Decision node is executed and it invokes the agent to classify the intent of the users query. 

3. Based on intent the next node in workflow is executed and response is set in Graphstate. 

4. When graphstate returns result the process_result() function is called at streamlit gui. AI Assistant will ask a question whether issue is resolved?. If not interrupt is set as ticket_creation_confirmation. When the graph resumes, it will proceed to ticket creation. 
5. Streamlit stores the pending interrupt.

6. Streamlit will validate the response and resumes the graph execution.

7. Streamlit updates the chat history. 



# IT Support Assistant Architecture

## High-Level Architecture

## Architecture Diagram

![IT Support Assistant Architecture](Arch_diag.png)

Technology Stack:


## Technology Stack

| Category | Technology |
|---|---|
| Programming Language | Python |
| Frontend | Streamlit |
| Agentic AI Framework | LangGraph |
| LLM Models | GPT-4o-mini, Gemini 2.5 Flash |
| RAG | Hybrid Retriever, Semantic Search, BM25 Keyword Search |
| Vector Database | FAISS |
| Embeddings | OpenAIEmbeddings |
| Conversational Memory | LangGraph State Management,Conditional routing|
| Checkpointing | LangGraph Checkpointer |
| Configuration | YAML |
| AI Concepts | Agentic AI, Tool Calling, RAG, Prompt Engineering |
| Document Processing | PyPDF, Docx2txtLoader |


                             
## Project Structure

```text
IT-Support-Assistant/
│
├── .env
├── app.py
├── Arch_diag.png
├── README.md
├── requirements.txt
│
├── config/
│   └── config.yaml
│
├── data/
│   ├── embeddings/
│   │   └── faiss_openai/
│   │       ├── index.faiss
│   │       └── index.pkl
│   │
│   └── Ticket/
│       ├── Emp_Database.csv
│       └── Ticket_Database.csv
││   
│
└── src/
    ├── agent/
    │   └── agent.py
    │
    ├── graph/
    │   └── graph.py
    │
    ├── guardrails/
    │   └── guardrail.py
    │
    ├── services/
    │   ├── generate_doc.py
    │   └── data/
    │       └── raw/
    │           └── knowledge_search_docs/
    │               ├── Email_Troubleshooting.docx
    │               ├── Laptop_Performance.docx
    │               ├── MFA_Troubleshooting.docx
    │               ├── VPN_Client_Configuration.docx
    │               ├── VPN_Connection_Troubleshooting.docx
    │               └── VPN_Password_Reset.docx
    │
    ├── states/
    │   ├── state_schema.py
    │   └── __init__.py
    │
    ├── tools/
    │   ├── all_tools.py
    │   └── __init__.py
    │
    └── utils/
        ├── config_loader.py
        ├── hybrid_retriever.py
        ├── loader.py
        ├── model_loader.py
        ├── retriever_bm25.py
        ├── retriever_faiss.py
        └── __init__.py
```

## Setup Instructions

Setup Instructions (Windows)

1. Navigate to the project folder.Open PowerShell and execute:

    cd "D:\remya\GEN_AI\GEN_AI\IT_Support_Assistant"

2. Open the project in Visual Studio Code

    code .

Typing this command opens the project folder in Visual Studio Code.

3. Check Python 3.11.Open the VS Code terminal (Ctrl + ~) and execute:

    py -3.11 --version

4. Create the virtual environment

    py -3.11 -m venv myenv

5. Allow script execution (if required).In PowerShell:

    Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass

6. Activate the virtual environment

    .\myenv\Scripts\Activate.ps1

Once activated, you should see (myenv) in your terminal prompt.

7. Upgrade pip

    python -m pip install --upgrade pip

8. Install project dependencies

    python -m pip install -r requirements.txt

9. Run the IT Support Assistant application

    python -m streamlit run app.py

Streamlit will start the application and display a local URL (usually http://localhost:8501) in the terminal. Open the URL in your browser to access the IT Support Assistant.

Notes:

Ensure Python 3.11 is installed.

Run the commands from the project root directory.

Activate the virtual environment before installing dependencies or running the application.

Configure model specifications, temperature, embedding models, top_k parameters etc to config.yaml

## Environment variable requirements

The application requires API keys to connect to configured LLM providers. Create a .env in the same root directory as app.py 

Configure the required API keys in the .env file.

Add the required API keys:

OPENAI_API_KEY=<specify_the_open_ai_api_key>

GEMINI_API_KEY=<specify_the_gemini_api_key> 

Replace place holder values with actual api keys. 

Do not commit .env or myenv/ to GitHub.

## How to run the application

1. Open the VScode terminal and go to project directory.

2. Activate the virtual environment

    .\myenv\Scripts\Activate.ps1

3. Once activated, you should see (myenv) in your terminal prompt.

4. Run the IT Support Assistant application

python -m streamlit run app.py

Streamlit will start the application and display a local URL (usually http://localhost:8501) in the terminal. Open the URL in your browser to access the IT Support Assistant.

5. Press Ctrl + c to stop the application. 

## SAMPLE INPUTS AND OUTPUTS

IT Support Assistant
AI-powered IT Helpdesk using LangGraph and RAG

I am facing laptop slowness. Its slow from past 1 hour.

To troubleshoot the slowness you're experiencing on your laptop, please follow these steps:

Save your open work to prevent any data loss.
Restart the laptop to refresh the system.
Close applications that are not currently required to free up resources.
Check available disk space to ensure there is enough storage for optimal performance.
Check whether approved operating system updates are pending and install them if necessary.
Verify that endpoint protection is running to ensure your laptop is secure.
If the laptop continues to be slow after trying these steps, please contact IT support and provide the laptop asset ID, affected applications, any error messages, and the approximate time when the issue started.

Was your issue resolved with the suggested solution? (yes/no)

no

Would you like me to create a support ticket?

Issue: I am facing laptop slowness. Its slow from past 1 hour.

Please answer yes or no.

yes

Ticket SA00007 created successfully for Martha. Category: Laptop Description: I am facing laptop slowness. Its slow from past 1 hour. Status: Open Priority: Medium

i want to check all my tickets

Here are all your tickets:

Ticket ID: SA00003

Category: Email
Description: Email sync issue
Status: WIP
Priority: Medium
Assignee: Meera
Ticket ID: SA00005

Category: MFA
Description: I am facing MFA issue. Unable to get OTP.
Status: Open
Priority: Medium
Assignee: Unassigned
Ticket ID: SA00007

Category: Laptop
Description: I am facing laptop slowness. It's slow from past 1 hour.
Status: Open
Priority: Medium
Assignee: Unassigned
If you need further assistance with any of these tickets, please let me know!

my laptop is slow. i want to create a ticket.

You already have an open ticket regarding your laptop slowness (Ticket ID: SA00007). Would you like to add more details to that existing ticket, or create a new one?

![Screenshot 1](Scrn1.png)

![Screenshot 2](Scrn2.png)

![Screenshot 3](Scrn3.png)

![Screenshot 4](Scrn4.png)

## Key decisions

Knowledge search node involves search through Hybrid RAG. This is only for learning and exploration purpose. It is not mandatorily mentioned to perform knowledge search through RAG. 

MultiLLM provider also is not part of problem statement. This was included for learning purpose.

Agent was introduced again for learning purpose also it was mentioned in the problem statement as a requirement. Otherwise it was tested without Agent and only with langraph workflow. 

## Limitation

Limited knowledge base created for this project. The quality and accuracy of document might differ.

Application is relies on external llm and is configured to connect to them with API keys.

 Ticket database contains limited data only for test purpose. It is created under assumption that ticket management will have its own workflow for ticket assignment and status alteration. Therefore limited the status of ticket to Open and assigned to as unassigned. 

This application only a prototype and is not intended for production grade in terms of optimization and multi-user memory solution.
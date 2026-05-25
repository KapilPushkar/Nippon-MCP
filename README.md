# Nippon MCP: Synthetic Q&A Generation Pipeline

## Overview
An automated data engineering pipeline that utilizes the Model Context Protocol (MCP) to generate structured Q&A pairs for LLM training. The system leverages a LangChain-Groq orchestration layer and a custom search server to dynamically retrieve context and synthesize factual datasets.

## Technical Stack
* **Language:** Python
* **LLM Engine:** Groq (LLaMA-3.3-70B-versatile)
* **Frameworks:** LangChain, MCP SDK (`mcp`), AsyncIO
* **Integrations:** Google Custom Search JSON API
* **Environment:** Managed via virtual environment (`.venv`)

## System Architecture
The pipeline is split into a decoupled client-server architecture using standard I/O (stdio) transport:

* **MCP Server (`server.py`):** A FastMCP implementation exposing a single `Google Search` tool. It securely handles Google CSE API requests to fetch top snippet results for targeted queries.
* **Orchestrator Client (`client.py`):** An asynchronous orchestrator that manages the LangChain logic and communicates with the MCP server. 

### Data Generation Flow
1. **Topic Generation:** The LLM autonomously generates niche topics related to the target domain (e.g., Nippon India Mutual Fund).
2. **Context Retrieval:** The client passes these topics to the MCP server, which queries the web and returns grounded text snippets.
3. **Q&A Synthesis:** The LLM processes the retrieved contexts to formulate highly factual, context-grounded Question/Answer pairs.
4. **Serialization:** Validated JSON outputs are extracted and saved to a structured CSV format (`qa_pairs_nippon_mutual_fund.csv`) for downstream fine-tuning operations.

## Setup & Execution

### Prerequisites
Create a `.env` file in the root directory with the following keys:
```env
GROQ_API_KEY=your_groq_key
CSE_API_KEY=your_google_search_key
CSE_ID=your_custom_search_engine_id

### Execution Steps
Bash
# Activate the virtual environment
.\.venv\Scripts\Activate.ps1

# Install required dependencies
pip install mcp requests python-dotenv langchain-groq langchain nest_asyncio

# Execute the orchestrator (the client will automatically spawn the server)
python client.py
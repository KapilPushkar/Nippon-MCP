import os, re, json, csv, asyncio
import nest_asyncio
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain.prompts import ChatPromptTemplate
from mcp.client.stdio import stdio_client, StdioServerParameters
from mcp import ClientSession

# ─── Load .env and secrets ─────────────────────────────────────────
load_dotenv()  # if you created a .env file
CSE_API_KEY  = os.getenv("CSE_API_KEY")
CSE_ID       = os.getenv("CSE_ID")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
if not (CSE_API_KEY and CSE_ID and GROQ_API_KEY):
    raise RuntimeError("Set CSE_API_KEY, CSE_ID & GROQ_API_KEY in your environment")

os.environ["CSE_API_KEY"]  = CSE_API_KEY
os.environ["CSE_ID"]       = CSE_ID
os.environ["GROQ_API_KEY"] = GROQ_API_KEY

# ─── Async IO patch for Jupyter/VSCode ―─────────────────────────────────
nest_asyncio.apply()

# ─── Initialize your LLM ―────────────────────────────────────────────
llm = ChatGroq(model_name="llama-3.3-70b-versatile", temperature=0.7)

# ─── Prepare the stdio-based MCP connector ―──────────────────────────
server_params = StdioServerParameters(
    command=os.path.join(os.getcwd(), ".venv", "Scripts", "python.exe"),
    args=["server.py"],
)

# ─── Prompt templates ―────────────────────────────────────────────────
topic_prompt = ChatPromptTemplate.from_messages([
    ("system", "You are an assistant that invents specific topics about Nippon India Mutual Fund."),
    ("user",   "List {num} unique, detailed topics (one per line) about Nippon India Mutual Fund.")
])
system_template = (
    "You are a Q&A generator focusing on Nippon India Mutual Fund. "
    "Return JSON list of {n} {{\"question\":\"...\",\"answer\":\"...\"}} objects."
)
user_template = """
Based on the following contexts (each numbered block) about Nippon India Mutual Fund,
generate {n} clear, factual Q&A pairs. Return ONLY valid JSON.
{contexts}
"""
qa_prompt = ChatPromptTemplate.from_messages([
    ("system", system_template),
    ("user",   user_template)
])

# ─── Main async loop inside one stdio_client context ────────────────
async def main():
    all_pairs, seen = [], set()
    NUM, TARGET = 25, 100

    # Spawn and keep alive `server.py` for the lifetime of this block
    async with stdio_client(server_params) as (reader, writer):
        session = ClientSession(reader, writer)
        await session.initialize()

        while len(all_pairs) < TARGET:
            # 1) Generate topics
            msgs = topic_prompt.format_prompt(num=NUM).to_messages()
            resp = llm.invoke(msgs)
            lines = getattr(resp, "content", "").splitlines()
            topics = [l.strip(" -") for l in lines if l.strip()]
            topics = [t for t in topics if t not in seen]
            seen.update(topics)

            # 2) Fetch each via the MCP tool
            blocks = []
            for i, topic in enumerate(topics, 1):
                snippet = await session.call_tool("google_search", {"query": topic})
                blocks.append(f"{i}. {topic}:\n{snippet}")
            joined = "\n\n".join(blocks)

            # 3) Generate Q&A
            msgs = qa_prompt.format_prompt(contexts=joined, n=NUM).to_messages()
            resp = llm.invoke(msgs)
            raw = getattr(resp, "content", "")
            clean = re.sub(r"^```(?:json)?", "", raw).rstrip("```").strip()
            try:
                batch = json.loads(clean)
            except:
                continue

            all_pairs.extend(batch)
            print(f"✅ +{len(batch)} → {len(all_pairs)} total")

        # 4) Save results
        to_save = all_pairs[:TARGET]
        with open("qa_pairs_nippon_mutual_fund.csv","w",newline="",encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=["question","answer"])
            writer.writeheader()
            writer.writerows(to_save)
        print("🎯 Done – saved 1,000 Q&A pairs.")

        await session.close()

# ─── Run it ────────────────────────────────────────────────────────
asyncio.get_event_loop().run_until_complete(main())


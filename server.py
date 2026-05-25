print("🔍 Starting SearchServer…")


import os, requests
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("SearchServer", dependencies=["requests"])

@mcp.tool()
def google_search(query: str) -> str:
    """
    Fetch top-3 snippets via Google CSE JSON API.
    Requires CSE_API_KEY & CSE_ID in env.
    """
    key, cx = os.environ["CSE_API_KEY"], os.environ["CSE_ID"]
    resp = requests.get(
        "https://www.googleapis.com/customsearch/v1",
        params={"key": key, "cx": cx, "q": query, "num": 3},
        timeout=10,
    )
    data = resp.json()
    if "items" not in data:
        return "No info found."
    return "\n\n".join(
        f"{item['title']}\n{item['snippet']}"
        for item in data["items"]
    )

if __name__ == "__main__":
    # transport="stdio" lets the client spawn this
    mcp.run(transport="stdio")





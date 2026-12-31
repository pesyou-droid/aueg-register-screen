"""Standard local stdio MCP adapter (requires the official Python MCP SDK)."""
from mcp.server.fastmcp import FastMCP
from screen import screen_many

mcp = FastMCP("aueg-register-screen")

@mcp.tool()
def screen_supplier(name: str, street: str = "", postal_code: str = "", city: str = "", country: str = "") -> dict:
    """Preliminarily match a legal entity against the official German BA public permit-holder list. Never a legal verdict."""
    return screen_many([{"name": name, "street": street, "postal_code": postal_code, "city": city, "country": country}])[0]

@mcp.tool()
def screen_suppliers(suppliers: list[dict[str, str]]) -> list[dict]:
    """Screen up to 500 company names and addresses using one official download. Optional keys: street, postal_code, city, country."""
    return screen_many(suppliers)

if __name__ == "__main__":
    mcp.run(transport="stdio")

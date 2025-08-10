"""
Utility to export current FastAPI OpenAPI schema to a Postman collection file.
Run after server is up: python -m chatbot.utils.openapi_to_postman http://localhost:8000 openapi.json postman_collection.json
"""
import sys
import json
import httpx


def openapi_to_postman(openapi: dict) -> dict:
    # Minimal conversion: map paths to items
    info = openapi.get("info", {})
    collection = {
        "info": {
            "name": info.get("title", "Chatbot API"),
            "schema": "https://schema.getpostman.com/json/collection/v2.1.0/collection.json",
        },
        "item": [],
    }
    servers = openapi.get("servers") or [{"url": ""}]
    base_url = servers[0].get("url", "")

    for path, methods in openapi.get("paths", {}).items():
        for method, meta in methods.items():
            name = meta.get("summary") or f"{method.upper()} {path}"
            item = {
                "name": name,
                "request": {
                    "method": method.upper(),
                    "url": {
                        "raw": base_url + path,
                        "host": [base_url],
                        "path": path.strip("/").split("/") if path != "/" else [],
                    },
                },
            }
            collection["item"].append(item)
    return collection


async def main(base_url: str, openapi_path: str, out_path: str):
    async with httpx.AsyncClient() as client:
        r = await client.get(f"{base_url}/{openapi_path}")
        r.raise_for_status()
        openapi = r.json()
    coll = openapi_to_postman(openapi)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(coll, f, indent=2)
    print(f"Saved Postman collection to {out_path}")


if __name__ == "__main__":
    if len(sys.argv) < 4:
        print("Usage: python -m chatbot.utils.openapi_to_postman <base_url> <openapi_path> <out.json>")
        sys.exit(1)
    import anyio

    anyio.run(main, sys.argv[1], sys.argv[2], sys.argv[3])

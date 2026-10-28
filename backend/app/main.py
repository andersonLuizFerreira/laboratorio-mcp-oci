from fastapi import FastAPI

app = FastAPI(title="Laboratório MCP")


@app.get("/health")
def health():
    return {"status": "ok"}

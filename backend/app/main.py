from fastapi import FastAPI

app = FastAPI(title="adlens")


@app.get("/health")
def health() -> dict:
    return {"ok": True}

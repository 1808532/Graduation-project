from fastapi import FastAPI

app = FastAPI(title="吃货废物导航 API")


@app.get("/health")
async def health():
    return {"status": "ok"}


from fastapi import FastAPI

app = FastAPI(title="Greenhouse Control API")

@app.get("/")
async def root():
    return {"message": "Greenhouse Control API is running"}
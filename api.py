from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List
from rag_engine import get_engine

app = FastAPI()

class RequestModel(BaseModel):
    query: str

class ResponseModel(BaseModel):
    recommended_assessments: List[dict]

@app.get("/health")
def health():
    return {"status": "healthy"}

@app.post("/recommend")
def recommend(request: RequestModel):
    engine = get_engine()
    results = engine.recommend(request.query, top_k=5)
    return {"recommended_assessments": results}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
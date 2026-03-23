"""
Kisan Saathi — FastAPI Backend
Run: uvicorn backend.api:app --reload --port 8000
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
import logging

from backend.rag_engine import generate_answer

logging.basicConfig(level=logging.INFO)
log = logging.getLogger(__name__)

app = FastAPI(
    title="Kisan Saathi API",
    description="RAG-powered government scheme assistant for Indian farmers",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─── Request / Response Models ────────────────────────────────────────────────
class FarmerProfile(BaseModel):
    state: Optional[str] = "Karnataka"
    crops: Optional[list[str]] = []
    land_size_acres: Optional[float] = None
    land_ownership: Optional[str] = "owned"  # owned / leased / tenant

class QueryRequest(BaseModel):
    query: str
    profile: Optional[FarmerProfile] = FarmerProfile()

class QueryResponse(BaseModel):
    answer: str
    sources: list[str]
    confidence: float
    used_web_fallback: bool
    scheme_names: list[str]

# ─── Routes ───────────────────────────────────────────────────────────────────
@app.get("/health")
def health():
    return {"status": "ok", "service": "Kisan Saathi"}

@app.post("/ask", response_model=QueryResponse)
def ask(req: QueryRequest):
    """
    Main endpoint. Ask any agriculture / scheme question.
    Include farmer profile for personalised results.
    """
    if not req.query.strip():
        raise HTTPException(status_code=400, detail="Query cannot be empty")

    log.info(f"Query: {req.query[:80]} | Profile: {req.profile}")

    profile_dict = req.profile.model_dump() if req.profile else {}
    result = generate_answer(req.query, profile_dict)

    return QueryResponse(**result)

@app.get("/schemes")
def list_schemes():
    """Return all scheme names and categories from the database."""
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).parent.parent))
    from data.scheme_sources import SCHEME_SOURCES
    return [
        {
            "scheme_name": s["scheme_name"],
            "full_name":   s["full_name"],
            "category":    s["category"],
            "tags":        s["tags"],
        }
        for s in SCHEME_SOURCES
    ]

@app.get("/crops")
def list_crops():
    """Return crop → scheme category mapping."""
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).parent.parent))
    from data.scheme_sources import CROP_TO_SCHEMES
    return CROP_TO_SCHEMES

# ─── Entry point ──────────────────────────────────────────────────────────────
if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.api:app", host="0.0.0.0", port=8000, reload=True)

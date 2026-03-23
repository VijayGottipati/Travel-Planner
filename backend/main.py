from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional, Any
from vector_db import query_vector_db, COLLECTIONS
from graph import app_workflow
from langgraph.checkpoint.memory import MemorySaver
from langchain_core.messages import HumanMessage

app = FastAPI(title="Travel Planner Hybrid Search API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

memory = MemorySaver()
graph = app_workflow.compile(checkpointer=memory)

class QueryRequest(BaseModel):
    collection: str
    query_text: str
    n_results: Optional[int] = 5
    filters: Optional[dict] = None
    profile_id: Optional[str] = None

class GraphRequest(BaseModel):
    thread_id: str
    message: str
    destination: Optional[str] = None
    departure: Optional[str] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    budget: Optional[float] = None
    currency: str = "USD"
    selected_cities: List[str] = []
    profile_id: str = "default_user"

@app.get("/health")
def health_check():
    return {"status": "ok"}

@app.post("/graph/invoke")
async def invoke_graph(req: GraphRequest):
    config = {"configurable": {"thread_id": req.thread_id}}
    
    # Only pass non-None values to avoid overwriting existing state
    inputs = {"messages": [HumanMessage(content=req.message)]}
    if req.destination: inputs["destination"] = req.destination
    if req.departure: inputs["departure"] = req.departure
    if req.start_date: inputs["start_date"] = req.start_date
    if req.end_date: inputs["end_date"] = req.end_date
    if req.budget: inputs["budget"] = req.budget
    if req.currency: inputs["currency"] = req.currency
    if req.selected_cities: inputs["selected_cities"] = req.selected_cities
    inputs["profile_id"] = req.profile_id
    
    result = graph.invoke(inputs, config)
    
    last_msg = ""
    all_ai_msgs = []
    if "messages" in result:
        for m in result["messages"]:
            if hasattr(m, "content") and m.type == "ai":
                all_ai_msgs.append(m.content)
        if all_ai_msgs:
            last_msg = all_ai_msgs[-1]
            
    return {
        "reply": last_msg,
        "all_messages": all_ai_msgs,
        "itinerary": result.get("itinerary"),
        "state": {
            "destination": result.get("destination"),
            "departure": result.get("departure"),
            "start_date": result.get("start_date"),
            "end_date": result.get("end_date"),
            "budget": result.get("budget"),
            "selected_cities": result.get("selected_cities")
        }
    }

@app.get("/collections")
def list_collections():
    return {"collections": list(COLLECTIONS.keys())}

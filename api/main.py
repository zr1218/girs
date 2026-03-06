"""
GIRS API - Main Entry Point

FastAPI application for Geopolitical Impact Rating System.
"""

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List, Optional, Dict
from datetime import datetime
import logging

from gdelt_processor import GDELTProcessor
from event_scorer import EventScorer
from graph_analyzer import GraphAnalyzer

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastAPI
app = FastAPI(
    title="GIRS API",
    description="Geopolitical Impact Rating System API",
    version="0.1.0"
)

# Initialize processors
gdelt_processor = GDELTProcessor()
event_scorer = EventScorer()
graph_analyzer = GraphAnalyzer()


# Data models
class EventInput(BaseModel):
    """Input event model."""
    actor1: str
    actor2: str
    event_code: str
    event_type: str
    goldstein: float
    mentions: int
    sources: int
    country: str


class ScoredEvent(BaseModel):
    """Output scored event model."""
    event_id: str
    date: str
    actor1: str
    actor2: str
    event_type: str
    power_score: float
    structure_score: float
    connectivity_score: float
    total_score: float
    star_rating: str


class GraphSummary(BaseModel):
    """Graph summary model."""
    num_countries: int
    num_relations: int
    graph_stress: float
    key_players: List[Dict]


# API endpoints
@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "name": "GIRS API",
        "version": "0.1.0",
        "description": "Geopolitical Impact Rating System"
    }


@app.get("/health")
async def health():
    """Health check endpoint."""
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}


@app.get("/events/top/{date}")
async def get_top_events(date: str, top_n: int = 5):
    """
    Get top impact events for a given date.
    
    Args:
        date: Date in YYYY-MM-DD format
        top_n: Number of events to return
        
    Returns:
        List of top scored events
    """
    try:
        # Fetch events from GDELT
        events_df = gdelt_processor.get_top_events(date=date, top_n=top_n*2)
        
        if events_df.empty:
            return {"events": [], "message": "No events found"}
        
        # Convert to structured format
        events = gdelt_processor.to_structured_output(events_df)
        
        # Score events
        scored = event_scorer.get_top_rated_events(events, top_n=top_n)
        
        # Convert to output format
        results = []
        for event in scored:
            results.append({
                "event_id": event.event_id,
                "date": event.date,
                "actor1": event.actor1,
                "actor2": event.actor2,
                "event_type": event.event_type,
                "power_score": event.power_score,
                "structure_score": event.structure_score,
                "connectivity_score": event.connectivity_score,
                "total_score": event.total_score,
                "star_rating": event.star_rating
            })
        
        return {"events": results, "count": len(results)}
        
    except Exception as e:
        logger.error(f"Error getting top events: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/events/score")
async def score_events(events: List[EventInput]):
    """
    Score a list of events.
    
    Args:
        events: List of events to score
        
    Returns:
        List of scored events
    """
    try:
        # Convert input to dict format
        event_dicts = [
            {
                "event_id": f"evt_{i}",
                "date": datetime.now().strftime("%Y-%m-%d"),
                "actor1": e.actor1,
                "actor2": e.actor2,
                "event_code": e.event_code,
                "event_type": e.event_type,
                "mentions": e.mentions,
                "sources": e.sources,
                "country": e.country
            }
            for i, e in enumerate(events)
        ]
        
        # Score events
        scored = event_scorer.score_events(event_dicts)
        
        # Convert to output format
        results = []
        for event in scored:
            results.append({
                "event_id": event.event_id,
                "date": event.date,
                "actor1": event.actor1,
                "actor2": event.actor2,
                "event_type": event.event_type,
                "power_score": event.power_score,
                "structure_score": event.structure_score,
                "connectivity_score": event.connectivity_score,
                "total_score": event.total_score,
                "star_rating": event.star_rating
            })
        
        return {"events": results, "count": len(results)}
        
    except Exception as e:
        logger.error(f"Error scoring events: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/graph/event")
async def add_event_to_graph(
    actor1: str,
    actor2: str,
    event_type: str,
    goldstein: float
):
    """
    Add an event to the graph.
    
    Args:
        actor1: First actor
        actor2: Second actor
        event_type: Type of event
        goldstein: Goldstein scale value
        
    Returns:
        Confirmation message
    """
    try:
        graph_analyzer.add_event(actor1, actor2, event_type, goldstein)
        
        return {
            "status": "success",
            "message": f"Added event: {actor1} → {actor2}"
        }
        
    except Exception as e:
        logger.error(f"Error adding event to graph: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/graph/summary")
async def get_graph_summary():
    """
    Get graph summary.
    
    Returns:
        Graph summary including key players and tensions
    """
    try:
        summary = graph_analyzer.get_summary()
        
        return summary
        
    except Exception as e:
        logger.error(f"Error getting graph summary: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/graph/stress")
async def get_graph_stress():
    """
    Get current graph stress level.
    
    Returns:
        Stress score (0-100)
    """
    try:
        stress = graph_analyzer.compute_graph_stress()
        
        return {
            "stress_level": stress,
            "interpretation": _interpret_stress(stress)
        }
        
    except Exception as e:
        logger.error(f"Error computing stress: {e}")
        raise HTTPException(status_code=500, detail=str(e))


def _interpret_stress(stress: float) -> str:
    """Interpret stress level."""
    if stress < 20:
        return "Low - Stable international relations"
    elif stress < 40:
        return "Moderate - Normal diplomatic activity"
    elif stress < 60:
        return "Elevated - Increased tensions"
    elif stress < 80:
        return "High - Significant international stress"
    else:
        return "Critical - Major global crisis"


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

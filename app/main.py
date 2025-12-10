from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Dict, Any, List, Optional
import logging
import asyncio
from datetime import datetime

from app.engine import WorkflowEngine
from app.tools import tool_registry
from app.database import db_manager
from app.models import GraphDefinition, NodeDefinition, EdgeDefinition, NodeType, EdgeType

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(title="Workflow Engine API", version="1.0.0")

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize workflow engine
engine = WorkflowEngine()

# Register all tools from the tool registry
for tool_name in tool_registry.list_tools():
    tool = tool_registry.get_tool(tool_name)
    engine.register_function(tool_name, tool.function)


# Pydantic models for API requests/responses
class CreateGraphRequest(BaseModel):
    name: str
    nodes: List[Dict[str, Any]]
    edges: List[Dict[str, Any]]
    start_node: str


class RunGraphRequest(BaseModel):
    graph_id: str
    initial_state: Dict[str, Any]


class CreateGraphResponse(BaseModel):
    graph_id: str
    message: str


class RunGraphResponse(BaseModel):
    run_id: str
    status: str
    message: str


class RunStateResponse(BaseModel):
    run_id: str
    status: str
    current_node: Optional[str]
    state: Dict[str, Any]
    logs: List[Dict[str, Any]]
    created_at: str
    updated_at: str


class GraphListResponse(BaseModel):
    graphs: List[Dict[str, Any]]


class RunListResponse(BaseModel):
    runs: List[Dict[str, Any]]


# API Endpoints
@app.post("/graph/create", response_model=CreateGraphResponse)
async def create_graph(request: CreateGraphRequest):
    """Create a new workflow graph"""
    try:
        # Convert dict nodes/edges to proper models
        nodes = []
        for node_data in request.nodes:
            node_def = NodeDefinition(**node_data)
            nodes.append(node_def)
        
        edges = []
        for edge_data in request.edges:
            edge_def = EdgeDefinition(**edge_data)
            edges.append(edge_def)
        
        # Create graph definition
        graph_def = GraphDefinition(
            name=request.name,
            nodes=nodes,
            edges=edges,
            start_node=request.start_node
        )
        
        # Save to engine and database
        graph_id = engine.create_graph(graph_def)
        db_manager.save_graph(graph_def.dict())
        
        logger.info(f"Created graph: {graph_id}")
        return CreateGraphResponse(graph_id=graph_id, message="Graph created successfully")
        
    except Exception as e:
        logger.error(f"Error creating graph: {e}")
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/graph/run", response_model=RunGraphResponse)
async def run_graph(request: RunGraphRequest, background_tasks: BackgroundTasks):
    """Run a workflow graph"""
    try:
        # Validate graph exists
        graph = engine.get_graph(request.graph_id)
        if not graph:
            raise HTTPException(status_code=404, detail="Graph not found")
        
        # Create initial run record first
        run_id = f"run_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{request.graph_id[:8]}"
        
        # Start workflow execution in background
        background_tasks.add_task(
            execute_workflow_background,
            request.graph_id,
            request.initial_state,
            run_id
        )
        
        logger.info(f"Started workflow run: {run_id}")
        return RunGraphResponse(
            run_id=run_id,
            status="running",
            message="Workflow started"
        )
        
    except Exception as e:
        logger.error(f"Error running graph: {e}")
        raise HTTPException(status_code=400, detail=str(e))


async def execute_workflow_background(graph_id: str, initial_state: Dict[str, Any], run_id: str):
    """Background task to execute workflow"""
    try:
        # Create initial run record in database
        from app.models import WorkflowState, WorkflowRun
        initial_run = WorkflowRun(
            id=run_id,
            graph_id=graph_id,
            state=WorkflowState(data=initial_state.copy()),
            status="running"
        )
        db_manager.save_run(initial_run.dict())
        
        # Execute workflow
        actual_run_id = await engine.run_workflow(graph_id, initial_state)
        logger.info(f"Workflow execution completed: {actual_run_id}")
        
        # Save final run to database
        run = engine.get_run(actual_run_id)
        if run:
            # Update with the provided run_id to maintain consistency
            run_data = run.dict()
            run_data["id"] = run_id  # Use the expected run_id
            db_manager.save_run(run_data)
            
    except Exception as e:
        logger.error(f"Error in background workflow execution: {e}")
        # Update run status to failed
        try:
            failed_run_data = {
                "id": run_id,
                "graph_id": graph_id,
                "status": "failed",
                "current_node": None,
                "state": {"error": str(e)},
                "logs": []
            }
            db_manager.save_run(failed_run_data)
        except:
            pass


@app.get("/graph/state/{run_id}", response_model=RunStateResponse)
async def get_run_state(run_id: str):
    """Get the current state of a workflow run"""
    try:
        # Try to get from engine first (for running runs)
        run = engine.get_run(run_id)
        
        # If not in engine, try database
        if not run:
            run_data = db_manager.get_run(run_id)
            if not run_data:
                raise HTTPException(status_code=404, detail="Run not found")
            
            return RunStateResponse(**run_data)
        
        return RunStateResponse(
            run_id=run.id,
            status=run.status,
            current_node=run.current_node,
            state=run.state.data,
            logs=[log.dict() for log in run.logs],
            created_at=run.created_at.isoformat(),
            updated_at=run.updated_at.isoformat()
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting run state: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/graph/list", response_model=GraphListResponse)
async def list_graphs():
    """List all available graphs"""
    try:
        graphs = db_manager.list_graphs()
        return GraphListResponse(graphs=graphs)
    except Exception as e:
        logger.error(f"Error listing graphs: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/graph/runs", response_model=RunListResponse)
async def list_runs(graph_id: Optional[str] = None):
    """List all runs, optionally filtered by graph_id"""
    try:
        runs = db_manager.list_runs(graph_id)
        return RunListResponse(runs=runs)
    except Exception as e:
        logger.error(f"Error listing runs: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/tools")
async def list_tools():
    """List all available tools"""
    try:
        tools = []
        for tool_name in tool_registry.list_tools():
            tool = tool_registry.get_tool(tool_name)
            tools.append({
                "name": tool.name,
                "description": tool.description
            })
        return {"tools": tools}
    except Exception as e:
        logger.error(f"Error listing tools: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "Workflow Engine API",
        "version": "1.0.0",
        "endpoints": {
            "create_graph": "POST /graph/create",
            "run_graph": "POST /graph/run", 
            "get_state": "GET /graph/state/{run_id}",
            "list_graphs": "GET /graph/list",
            "list_runs": "GET /graph/runs",
            "list_tools": "GET /tools"
        }
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

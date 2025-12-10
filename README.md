# Workflow Engine API

A simplified workflow engine inspired by LangGraph, built with FastAPI and Python. This project implements a minimal but powerful agent workflow system with nodes, edges, state management, and execution control.

## Features

- **Graph Engine**: Create workflows with nodes and edges
- **State Management**: Shared state flows between nodes
- **Node Types**: Function, conditional, and loop nodes
- **Edge Types**: Direct, conditional, and loop edges
- **Tool Registry**: Register and use Python functions as tools
- **Async Execution**: Background task execution for long-running workflows
- **Database Persistence**: SQLite database for storing graphs and runs
- **REST API**: Complete FastAPI endpoints for workflow management

## Quick Start

### Installation

```bash
# Clone the repository
git clone <repository-url>
cd workflow-engine

# Install dependencies
pip install -r requirements.txt
```

### Running the Server

```bash
# Start the FastAPI server
python -m app.main

# Or use uvicorn directly
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

The API will be available at `http://localhost:8000`

## API Endpoints

### Core Endpoints

- `POST /graph/create` - Create a new workflow graph
- `POST /graph/run` - Execute a workflow graph
- `GET /graph/state/{run_id}` - Get the current state of a workflow run
- `GET /graph/list` - List all available graphs
- `GET /graph/runs` - List all workflow runs
- `GET /tools` - List all available tools

### Root Endpoint

- `GET /` - API information and available endpoints

## Example Usage

### 1. Create a Code Review Workflow

```bash
curl -X POST "http://localhost:8000/graph/create" \
-H "Content-Type: application/json" \
-d '{
  "name": "Code Review Mini-Agent",
  "nodes": [
    {
      "id": "extract_functions",
      "type": "function",
      "function_name": "extract_functions"
    },
    {
      "id": "check_complexity",
      "type": "function", 
      "function_name": "check_complexity"
    },
    {
      "id": "detect_issues",
      "type": "function",
      "function_name": "detect_basic_issues"
    },
    {
      "id": "suggest_improvements",
      "type": "function",
      "function_name": "suggest_improvements"
    },
    {
      "id": "check_quality",
      "type": "conditional",
      "condition": "state.get(\"quality_score\", 0) >= 75"
    },
    {
      "id": "quality_loop",
      "type": "loop",
      "loop_condition": "state.get(\"quality_score\", 0) < 75",
      "max_iterations": 5
    }
  ],
  "edges": [
    {
      "from_node": "extract_functions",
      "to_node": "check_complexity",
      "type": "direct"
    },
    {
      "from_node": "check_complexity", 
      "to_node": "detect_issues",
      "type": "direct"
    },
    {
      "from_node": "detect_issues",
      "to_node": "suggest_improvements",
      "type": "direct"
    },
    {
      "from_node": "suggest_improvements",
      "to_node": "check_quality",
      "type": "direct"
    },
    {
      "from_node": "check_quality",
      "to_node": "quality_loop",
      "type": "conditional",
      "condition": "state.get(\"quality_score\", 0) < 75"
    },
    {
      "from_node": "quality_loop",
      "to_node": "suggest_improvements",
      "type": "loop"
    }
  ],
  "start_node": "extract_functions"
}'
```

### 2. Run the Workflow

```bash
curl -X POST "http://localhost:8000/graph/run" \
-H "Content-Type: application/json" \
-d '{
  "graph_id": "your-graph-id-here",
  "initial_state": {
    "code": "def calculate_total(items):\n    total = 0\n    for item in items:\n        if item[\"price\"] > 0:\n            total += item[\"price\"] * item[\"quantity\"]\n    return total"
  }
}'
```

### 3. Check Workflow Status

```bash
curl -X GET "http://localhost:8000/graph/state/run_20251210_134633_256a5a22"
```

## Architecture

### Core Components

1. **WorkflowEngine** (`app/engine.py`): Core execution engine
2. **Models** (`app/models.py`): Pydantic models for graphs, nodes, runs
3. **Database** (`app/database.py`): SQLite persistence layer
4. **Tools** (`app/tools.py`): Tool registry and code analysis functions
5. **Workflows** (`app/workflows.py`): Predefined workflow examples
6. **API** (`app/main.py`): FastAPI endpoints and application logic

### Node Types

- **Function Nodes**: Execute registered tools/functions
- **Conditional Nodes**: Control flow based on state conditions
- **Loop Nodes**: Handle iteration with max iteration limits

### Edge Types

- **Direct**: Simple sequential connection
- **Conditional**: Route based on condition evaluation
- **Loop**: Back-edge for iterative processing

### State Management

State is a dictionary that flows between nodes. Each node can:
- Read from the current state
- Modify the state by returning a dictionary
- Access state via `state.get("key", default)`

## Available Tools

### Code Analysis Tools

1. **extract_functions**: Extract function definitions from Python code
2. **check_complexity**: Analyze complexity metrics for functions
3. **detect_basic_issues**: Find code quality issues (long lines, TODOs, naming)
4. **suggest_improvements**: Generate improvement suggestions based on analysis

## Example Workflows

### Code Review Mini-Agent (Option A)

1. Extract functions from code
2. Check complexity metrics
3. Detect basic issues
4. Suggest improvements
5. Loop until quality_score >= 75

### Summarization + Refinement (Option B)

1. Split text into chunks
2. Generate summaries
3. Merge summaries
4. Refine final summary
5. Stop when summary length under 500 characters

### Data Quality Pipeline (Option C)

1. Profile data
2. Identify anomalies
3. Generate rules
4. Apply rules
5. Loop until anomaly count <= 5

## Testing

Run the test script to verify functionality:

```bash
python test_workflow.py
```

This will:
- Create a code review workflow
- Run it with sample code
- Display results and execution logs

## Database

The system uses SQLite for persistence:
- Database file: `workflow_engine.db`
- Tables: `graphs` and `runs`
- Automatic schema creation on startup

## Configuration

- Server runs on `0.0.0.0:8000` by default
- CORS enabled for all origins (development mode)
- Logging set to INFO level
- SQLite database in project root

## What Would I Improve With More Time

1. **Enhanced Error Handling**: More granular error types and recovery mechanisms
2. **WebSocket Support**: Real-time workflow execution streaming
3. **Advanced Scheduling**: Cron-based workflow scheduling
4. **Authentication/Authorization**: User management and workflow permissions
5. **Visual Workflow Builder**: Web UI for creating workflows graphically
6. **Parallel Execution**: Support for running nodes in parallel
7. **Plugin System**: Dynamic tool loading and management
8. **Monitoring & Metrics**: Performance tracking and alerting
9. **Workflow Templates**: Pre-built templates for common use cases
10. **Advanced State Management**: State versioning and rollback capabilities

## Technical Notes

- Built with Python 3.12+
- Uses Pydantic for data validation
- SQLAlchemy for database ORM
- FastAPI for REST API
- Async/await for concurrent execution
- Type hints throughout for better code clarity

## License

This project is part of an AI Engineering Internship assignment.

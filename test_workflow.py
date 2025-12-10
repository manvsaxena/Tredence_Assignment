#!/usr/bin/env python3
"""
Test script to run the workflow engine directly
"""

import asyncio
import sys
import os

# Add the app directory to the path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'app'))

from app.engine import WorkflowEngine
from app.tools import tool_registry
from app.models import GraphDefinition, NodeDefinition, EdgeDefinition, NodeType, EdgeType
from app.workflows import create_code_review_workflow, get_code_review_sample


async def test_workflow():
    """Test the workflow engine with the code review example"""
    
    # Initialize engine
    engine = WorkflowEngine()
    
    # Register tools
    for tool_name in tool_registry.list_tools():
        tool = tool_registry.get_tool(tool_name)
        engine.register_function(tool_name, tool.function)
    
    # Create workflow
    workflow = create_code_review_workflow()
    graph_id = engine.create_graph(workflow)
    
    print(f"Created workflow graph: {graph_id}")
    
    # Get sample data
    sample_data = get_code_review_sample()
    print(f"Sample code length: {len(sample_data['code'])} characters")
    
    # Run workflow
    try:
        run_id = await engine.run_workflow(graph_id, sample_data)
        print(f"Workflow completed with run ID: {run_id}")
        
        # Get results
        run = engine.get_run(run_id)
        if run:
            print(f"Final status: {run.status}")
            print(f"Quality score: {run.state.data.get('quality_score', 'N/A')}")
            print(f"Functions found: {run.state.data.get('function_count', 0)}")
            print(f"Issues detected: {run.state.data.get('issue_count', 0)}")
            print(f"Suggestions: {run.state.data.get('suggestion_count', 0)}")
            
            print("\nExecution logs:")
            for log in run.logs:
                print(f"  - {log.node_id}: {log.action} - {log.message}")
        else:
            print("Run not found!")
            
    except Exception as e:
        print(f"Error running workflow: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(test_workflow())

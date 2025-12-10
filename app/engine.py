from typing import Dict, Any, List, Optional, Callable
import asyncio
import logging
from datetime import datetime
from app.models import (
    GraphDefinition, WorkflowState, WorkflowRun, ExecutionLog,
    NodeDefinition, EdgeDefinition, NodeType, EdgeType
)

logger = logging.getLogger(__name__)


class WorkflowEngine:
    def __init__(self):
        self.functions: Dict[str, Callable] = {}
        self.graphs: Dict[str, GraphDefinition] = {}
        self.runs: Dict[str, WorkflowRun] = {}
    
    def register_function(self, name: str, function: Callable):
        """Register a function that can be used in workflow nodes"""
        self.functions[name] = function
        logger.info(f"Registered function: {name}")
    
    def create_graph(self, graph_def: GraphDefinition) -> str:
        """Create and store a workflow graph"""
        # Validate that all node functions exist
        for node in graph_def.nodes:
            if node.type == NodeType.FUNCTION and node.function_name:
                if node.function_name not in self.functions:
                    raise ValueError(f"Function '{node.function_name}' not registered")
        
        self.graphs[graph_def.id] = graph_def
        logger.info(f"Created graph: {graph_def.id}")
        return graph_def.id
    
    def get_graph(self, graph_id: str) -> Optional[GraphDefinition]:
        """Retrieve a graph by ID"""
        return self.graphs.get(graph_id)
    
    def _evaluate_condition(self, condition: str, state: WorkflowState) -> bool:
        """Evaluate a condition string against the current state"""
        try:
            # Create a safe evaluation context
            context = {"state": state.data}
            return eval(condition, {"__builtins__": {}}, context)
        except Exception as e:
            logger.error(f"Error evaluating condition '{condition}': {e}")
            return False
    
    def _get_next_node(self, current_node_id: str, graph: GraphDefinition, state: WorkflowState) -> Optional[str]:
        """Determine the next node to execute based on edges"""
        # Find all outgoing edges from current node
        outgoing_edges = [edge for edge in graph.edges if edge.from_node == current_node_id]
        
        if not outgoing_edges:
            return None  # End of workflow
        
        for edge in outgoing_edges:
            if edge.type == EdgeType.DIRECT:
                return edge.to_node
            elif edge.type == EdgeType.CONDITIONAL:
                if self._evaluate_condition(edge.condition or "True", state):
                    return edge.to_node
        
        return None
    
    async def _execute_node(self, node: NodeDefinition, state: WorkflowState, run: WorkflowRun) -> bool:
        """Execute a single node and update state"""
        try:
            run.current_node = node.id
            run.updated_at = datetime.now()
            
            log_entry = ExecutionLog(
                node_id=node.id,
                action="start",
                state_snapshot=state.data.copy(),
                message=f"Starting execution of node {node.id}"
            )
            run.logs.append(log_entry)
            
            if node.type == NodeType.FUNCTION:
                if not node.function_name:
                    raise ValueError(f"Function node {node.id} missing function_name")
                
                func = self.functions[node.function_name]
                result = func(state.data)
                
                # Update state with function result
                if isinstance(result, dict):
                    state.data.update(result)
                else:
                    state.data["last_result"] = result
                
                log_entry = ExecutionLog(
                    node_id=node.id,
                    action="complete",
                    state_snapshot=state.data.copy(),
                    message=f"Completed function {node.function_name}"
                )
                run.logs.append(log_entry)
                
            elif node.type == NodeType.CONDITIONAL:
                # Conditional nodes don't modify state, just control flow
                log_entry = ExecutionLog(
                    node_id=node.id,
                    action="complete",
                    message=f"Evaluated conditional node {node.id}"
                )
                run.logs.append(log_entry)
                
            elif node.type == NodeType.LOOP:
                # Loop nodes handle iteration control
                log_entry = ExecutionLog(
                    node_id=node.id,
                    action="complete",
                    message=f"Loop node {node.id} processed"
                )
                run.logs.append(log_entry)
            
            return True
            
        except Exception as e:
            logger.error(f"Error executing node {node.id}: {e}")
            log_entry = ExecutionLog(
                node_id=node.id,
                action="error",
                message=f"Error: {str(e)}"
            )
            run.logs.append(log_entry)
            return False
    
    async def run_workflow(self, graph_id: str, initial_state: Dict[str, Any]) -> str:
        """Execute a workflow and return the run ID"""
        if graph_id not in self.graphs:
            raise ValueError(f"Graph {graph_id} not found")
        
        graph = self.graphs[graph_id]
        state = WorkflowState(data=initial_state.copy())
        
        run = WorkflowRun(
            graph_id=graph_id,
            state=state,
            current_node=graph.start_node
        )
        
        self.runs[run.id] = run
        logger.info(f"Starting workflow run: {run.id}")
        
        # Execute workflow
        current_node_id = graph.start_node
        loop_counters: Dict[str, int] = {}
        
        while current_node_id:
            node = next((n for n in graph.nodes if n.id == current_node_id), None)
            if not node:
                logger.error(f"Node {current_node_id} not found in graph")
                run.status = "failed"
                break
            
            # Handle loop nodes
            if node.type == NodeType.LOOP:
                loop_counters[current_node_id] = loop_counters.get(current_node_id, 0) + 1
                
                if loop_counters[current_node_id] > node.max_iterations:
                    logger.warning(f"Node {current_node_id} exceeded max iterations")
                    break
                
                # Check loop condition
                if node.loop_condition and not self._evaluate_condition(node.loop_condition, state):
                    # Exit loop, move to next node
                    current_node_id = self._get_next_node(current_node_id, graph, state)
                    loop_counters[current_node_id] = 0  # Reset counter
                    continue
            
            # Execute the current node
            success = await self._execute_node(node, state, run)
            if not success:
                run.status = "failed"
                break
            
            # Determine next node
            current_node_id = self._get_next_node(current_node_id, graph, state)
        
        if run.status != "failed":
            run.status = "completed"
            run.current_node = None
        
        run.updated_at = datetime.now()
        logger.info(f"Workflow run {run.id} completed with status: {run.status}")
        
        return run.id
    
    def get_run(self, run_id: str) -> Optional[WorkflowRun]:
        """Get a workflow run by ID"""
        return self.runs.get(run_id)
    
    def get_run_state(self, run_id: str) -> Optional[WorkflowState]:
        """Get the current state of a workflow run"""
        run = self.runs.get(run_id)
        return run.state if run else None

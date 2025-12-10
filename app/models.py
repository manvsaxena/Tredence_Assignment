from typing import Dict, Any, List, Optional, Callable, Union
from pydantic import BaseModel, Field
from enum import Enum
import uuid
from datetime import datetime


class NodeType(str, Enum):
    FUNCTION = "function"
    CONDITIONAL = "conditional"
    LOOP = "loop"


class EdgeType(str, Enum):
    DIRECT = "direct"
    CONDITIONAL = "conditional"
    LOOP = "loop"


class NodeDefinition(BaseModel):
    id: str
    type: NodeType
    function_name: Optional[str] = None
    condition: Optional[str] = None  # For conditional nodes
    loop_condition: Optional[str] = None  # For loop nodes
    max_iterations: int = 10  # For loop nodes


class EdgeDefinition(BaseModel):
    from_node: str
    to_node: str
    type: EdgeType = EdgeType.DIRECT
    condition: Optional[str] = None  # For conditional edges


class GraphDefinition(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    nodes: List[NodeDefinition]
    edges: List[EdgeDefinition]
    start_node: str


class WorkflowState(BaseModel):
    data: Dict[str, Any] = Field(default_factory=dict)
    metadata: Dict[str, Any] = Field(default_factory=dict)


class ExecutionLog(BaseModel):
    timestamp: datetime = Field(default_factory=datetime.now)
    node_id: str
    action: str
    state_snapshot: Optional[Dict[str, Any]] = None
    message: Optional[str] = None


class WorkflowRun(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    graph_id: str
    status: str = "running"  # running, completed, failed
    current_node: Optional[str] = None
    state: WorkflowState
    logs: List[ExecutionLog] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)


class ToolDefinition(BaseModel):
    name: str
    description: str
    function: Callable  # This won't be serialized, but kept for runtime

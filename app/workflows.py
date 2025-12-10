"""
Example workflow implementations
"""

from app.models import GraphDefinition, NodeDefinition, EdgeDefinition, NodeType, EdgeType


def create_code_review_workflow() -> GraphDefinition:
    """
    Create the Code Review Mini-Agent workflow (Option A)
    
    Workflow steps:
    1. Extract functions - Analyze code and extract function definitions
    2. Check complexity - Calculate complexity metrics for each function
    3. Detect basic issues - Find code quality issues
    4. Suggest improvements - Generate improvement suggestions
    5. Loop until quality_score >= threshold
    """
    
    nodes = [
        NodeDefinition(
            id="extract_functions",
            type=NodeType.FUNCTION,
            function_name="extract_functions"
        ),
        NodeDefinition(
            id="check_complexity", 
            type=NodeType.FUNCTION,
            function_name="check_complexity"
        ),
        NodeDefinition(
            id="detect_issues",
            type=NodeType.FUNCTION,
            function_name="detect_basic_issues"
        ),
        NodeDefinition(
            id="suggest_improvements",
            type=NodeType.FUNCTION,
            function_name="suggest_improvements"
        ),
        NodeDefinition(
            id="check_quality",
            type=NodeType.CONDITIONAL,
            condition='state.get("quality_score", 0) >= 75'
        ),
        NodeDefinition(
            id="quality_loop",
            type=NodeType.LOOP,
            loop_condition='state.get("quality_score", 0) < 75',
            max_iterations=5
        )
    ]
    
    edges = [
        # Main workflow flow
        EdgeDefinition(
            from_node="extract_functions",
            to_node="check_complexity",
            type=EdgeType.DIRECT
        ),
        EdgeDefinition(
            from_node="check_complexity",
            to_node="detect_issues",
            type=EdgeType.DIRECT
        ),
        EdgeDefinition(
            from_node="detect_issues",
            to_node="suggest_improvements",
            type=EdgeType.DIRECT
        ),
        EdgeDefinition(
            from_node="suggest_improvements",
            to_node="check_quality",
            type=EdgeType.DIRECT
        ),
        
        # Conditional flow - if quality is good, end workflow
        EdgeDefinition(
            from_node="check_quality",
            to_node="quality_loop",
            type=EdgeType.CONDITIONAL,
            condition='state.get("quality_score", 0) < 75'
        ),
        
        # Loop back to suggest improvements if quality is low
        EdgeDefinition(
            from_node="quality_loop",
            to_node="suggest_improvements",
            type=EdgeType.LOOP
        )
    ]
    
    return GraphDefinition(
        name="Code Review Mini-Agent",
        nodes=nodes,
        edges=edges,
        start_node="extract_functions"
    )


def create_summarization_workflow() -> GraphDefinition:
    """
    Create the Summarization + Refinement workflow (Option B)
    
    Workflow steps:
    1. Split text into chunks
    2. Generate summaries
    3. Merge summaries
    4. Refine final summary
    5. Stop when summary length under a limit
    """
    
    nodes = [
        NodeDefinition(
            id="split_text",
            type=NodeType.FUNCTION,
            function_name="split_text_chunks"
        ),
        NodeDefinition(
            id="generate_summaries",
            type=NodeType.FUNCTION,
            function_name="generate_chunk_summaries"
        ),
        NodeDefinition(
            id="merge_summaries",
            type=NodeType.FUNCTION,
            function_name="merge_summaries"
        ),
        NodeDefinition(
            id="refine_summary",
            type=NodeType.FUNCTION,
            function_name="refine_final_summary"
        ),
        NodeDefinition(
            id="check_length",
            type=NodeType.CONDITIONAL,
            condition='len(state.get("final_summary", "")) <= 500'
        ),
        NodeDefinition(
            id="length_loop",
            type=NodeType.LOOP,
            loop_condition='len(state.get("final_summary", "")) > 500',
            max_iterations=3
        )
    ]
    
    edges = [
        EdgeDefinition(
            from_node="split_text",
            to_node="generate_summaries",
            type=EdgeType.DIRECT
        ),
        EdgeDefinition(
            from_node="generate_summaries",
            to_node="merge_summaries",
            type=EdgeType.DIRECT
        ),
        EdgeDefinition(
            from_node="merge_summaries",
            to_node="refine_summary",
            type=EdgeType.DIRECT
        ),
        EdgeDefinition(
            from_node="refine_summary",
            to_node="check_length",
            type=EdgeType.DIRECT
        ),
        EdgeDefinition(
            from_node="check_length",
            to_node="length_loop",
            type=EdgeType.CONDITIONAL,
            condition='len(state.get("final_summary", "")) > 500'
        ),
        EdgeDefinition(
            from_node="length_loop",
            to_node="refine_summary",
            type=EdgeType.LOOP
        )
    ]
    
    return GraphDefinition(
        name="Summarization + Refinement",
        nodes=nodes,
        edges=edges,
        start_node="split_text"
    )


def create_data_quality_workflow() -> GraphDefinition:
    """
    Create the Data Quality Pipeline workflow (Option C)
    
    Workflow steps:
    1. Profile data
    2. Identify anomalies
    3. Generate rules
    4. Apply rules
    5. Loop until anomaly count is small
    """
    
    nodes = [
        NodeDefinition(
            id="profile_data",
            type=NodeType.FUNCTION,
            function_name="profile_dataset"
        ),
        NodeDefinition(
            id="identify_anomalies",
            type=NodeType.FUNCTION,
            function_name="identify_data_anomalies"
        ),
        NodeDefinition(
            id="generate_rules",
            type=NodeType.FUNCTION,
            function_name="generate_quality_rules"
        ),
        NodeDefinition(
            id="apply_rules",
            type=NodeType.FUNCTION,
            function_name="apply_quality_rules"
        ),
        NodeDefinition(
            id="check_anomalies",
            type=NodeType.CONDITIONAL,
            condition='state.get("anomaly_count", 0) <= 5'
        ),
        NodeDefinition(
            id="anomaly_loop",
            type=NodeType.LOOP,
            loop_condition='state.get("anomaly_count", 0) > 5',
            max_iterations=10
        )
    ]
    
    edges = [
        EdgeDefinition(
            from_node="profile_data",
            to_node="identify_anomalies",
            type=EdgeType.DIRECT
        ),
        EdgeDefinition(
            from_node="identify_anomalies",
            to_node="generate_rules",
            type=EdgeType.DIRECT
        ),
        EdgeDefinition(
            from_node="generate_rules",
            to_node="apply_rules",
            type=EdgeType.DIRECT
        ),
        EdgeDefinition(
            from_node="apply_rules",
            to_node="check_anomalies",
            type=EdgeType.DIRECT
        ),
        EdgeDefinition(
            from_node="check_anomalies",
            to_node="anomaly_loop",
            type=EdgeType.CONDITIONAL,
            condition='state.get("anomaly_count", 0) > 5'
        ),
        EdgeDefinition(
            from_node="anomaly_loop",
            to_node="identify_anomalies",
            type=EdgeType.LOOP
        )
    ]
    
    return GraphDefinition(
        name="Data Quality Pipeline",
        nodes=nodes,
        edges=edges,
        start_node="profile_data"
    )


# Sample code for testing the code review workflow
SAMPLE_CODE = """
def calculate_total(items):
    total = 0
    for item in items:
        if item['price'] > 0:
            total += item['price'] * item['quantity']
    return total

def process_order(order_data):
    # TODO: Add validation
    if not order_data:
        return None
    
    items = order_data.get('items', [])
    total = calculate_total(items)
    
    # Apply discount if applicable
    if total > 1000:
        total *= 0.9
    
    return {
        'total': total,
        'item_count': len(items),
        'discount_applied': total > 1000
    }

def generate_report(data):
    report_lines = []
    for record in data:
        line = f"Record {record['id']}: {record['name']} - ${record['value']}"
        report_lines.append(line)
    
    return "\\n".join(report_lines)
"""


def get_code_review_sample():
    """Get sample data for testing the code review workflow"""
    return {
        "code": SAMPLE_CODE,
        "quality_threshold": 75
    }

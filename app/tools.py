from typing import Dict, Any, List
import ast
import re
from app.models import ToolDefinition


class ToolRegistry:
    def __init__(self):
        self.tools: Dict[str, ToolDefinition] = {}
    
    def register_tool(self, name: str, description: str, function):
        """Register a tool that can be used by workflow nodes"""
        tool = ToolDefinition(
            name=name,
            description=description,
            function=function
        )
        self.tools[name] = tool
    
    def get_tool(self, name: str) -> ToolDefinition:
        """Get a tool by name"""
        if name not in self.tools:
            raise ValueError(f"Tool '{name}' not found")
        return self.tools[name]
    
    def list_tools(self) -> List[str]:
        """List all registered tool names"""
        return list(self.tools.keys())


# Code Analysis Tools
def extract_functions(state: Dict[str, Any]) -> Dict[str, Any]:
    """Extract functions from code and store them in state"""
    code = state.get("code", "")
    try:
        tree = ast.parse(code)
        functions = []
        
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                func_info = {
                    "name": node.name,
                    "line": node.lineno,
                    "args": [arg.arg for arg in node.args.args],
                    "docstring": ast.get_docstring(node)
                }
                functions.append(func_info)
        
        state["extracted_functions"] = functions
        state["function_count"] = len(functions)
        
    except SyntaxError as e:
        state["syntax_error"] = str(e)
        state["extracted_functions"] = []
        state["function_count"] = 0
    
    return state


def check_complexity(state: Dict[str, Any]) -> Dict[str, Any]:
    """Check complexity of extracted functions"""
    functions = state.get("extracted_functions", [])
    complexity_scores = {}
    total_complexity = 0
    
    code = state.get("code", "")
    try:
        tree = ast.parse(code)
        
        for func_name in [f["name"] for f in functions]:
            # Simple complexity: count statements + nested structures
            complexity = 0
            for node in ast.walk(tree):
                if isinstance(node, (ast.If, ast.For, ast.While, ast.Try)):
                    complexity += 1
                elif isinstance(node, ast.FunctionDef) and node.name == func_name:
                    # Count statements in this function
                    complexity += len([n for n in ast.walk(node) if isinstance(n, ast.stmt)])
            
            complexity_scores[func_name] = complexity
            total_complexity += complexity
    
    except SyntaxError:
        pass
    
    state["complexity_scores"] = complexity_scores
    state["total_complexity"] = total_complexity
    
    # Calculate average complexity
    if functions:
        state["avg_complexity"] = total_complexity / len(functions)
    else:
        state["avg_complexity"] = 0
    
    return state


def detect_basic_issues(state: Dict[str, Any]) -> Dict[str, Any]:
    """Detect basic code quality issues"""
    code = state.get("code", "")
    issues = []
    
    # Check for long lines
    lines = code.split('\n')
    for i, line in enumerate(lines, 1):
        if len(line) > 100:
            issues.append({
                "type": "long_line",
                "line": i,
                "message": f"Line too long ({len(line)} characters)"
            })
    
    # Check for TODO/FIXME comments
    todo_pattern = re.compile(r'#\s*(TODO|FIXME|XXX)', re.IGNORECASE)
    for i, line in enumerate(lines, 1):
        if todo_pattern.search(line):
            issues.append({
                "type": "todo_comment",
                "line": i,
                "message": "TODO/FIXME comment found"
            })
    
    # Check function naming (should be snake_case)
    functions = state.get("extracted_functions", [])
    for func in functions:
        name = func["name"]
        if not re.match(r'^[a-z_][a-z0-9_]*$', name):
            issues.append({
                "type": "naming_convention",
                "line": func["line"],
                "message": f"Function '{name}' should follow snake_case naming"
            })
    
    # Check for functions without docstrings
    for func in functions:
        if not func.get("docstring"):
            issues.append({
                "type": "missing_docstring",
                "line": func["line"],
                "message": f"Function '{func['name']}' missing docstring"
            })
    
    state["detected_issues"] = issues
    state["issue_count"] = len(issues)
    
    return state


def suggest_improvements(state: Dict[str, Any]) -> Dict[str, Any]:
    """Suggest improvements based on analysis"""
    suggestions = []
    
    # Complexity-based suggestions
    avg_complexity = state.get("avg_complexity", 0)
    if avg_complexity > 10:
        suggestions.append({
            "type": "complexity",
            "message": "Consider breaking down complex functions into smaller ones"
        })
    
    # Issue-based suggestions
    issues = state.get("detected_issues", [])
    issue_types = set(issue["type"] for issue in issues)
    
    if "long_line" in issue_types:
        suggestions.append({
            "type": "formatting",
            "message": "Break long lines to improve readability"
        })
    
    if "missing_docstring" in issue_types:
        suggestions.append({
            "type": "documentation",
            "message": "Add docstrings to improve code documentation"
        })
    
    if "naming_convention" in issue_types:
        suggestions.append({
            "type": "naming",
            "message": "Follow Python naming conventions (snake_case for functions)"
        })
    
    # Function count suggestions
    func_count = state.get("function_count", 0)
    if func_count == 0:
        suggestions.append({
            "type": "structure",
            "message": "Consider breaking code into functions for better organization"
        })
    elif func_count > 20:
        suggestions.append({
            "type": "structure",
            "message": "Consider organizing functions into modules/classes"
        })
    
    state["suggestions"] = suggestions
    state["suggestion_count"] = len(suggestions)
    
    # Calculate quality score (0-100)
    quality_score = 100
    
    # Deduct points for issues
    quality_score -= min(30, state.get("issue_count", 0) * 5)
    
    # Deduct points for high complexity
    quality_score -= min(20, max(0, avg_complexity - 5) * 2)
    
    # Deduct points for missing docstrings
    missing_docs = len([i for i in issues if i["type"] == "missing_docstring"])
    quality_score -= min(20, missing_docs * 3)
    
    state["quality_score"] = max(0, quality_score)
    
    return state


# Initialize tool registry and register tools
tool_registry = ToolRegistry()

tool_registry.register_tool(
    "extract_functions",
    "Extract function definitions from Python code",
    extract_functions
)

tool_registry.register_tool(
    "check_complexity",
    "Analyze complexity of extracted functions",
    check_complexity
)

tool_registry.register_tool(
    "detect_basic_issues",
    "Detect basic code quality issues",
    detect_basic_issues
)

tool_registry.register_tool(
    "suggest_improvements",
    "Suggest improvements based on code analysis",
    suggest_improvements
)

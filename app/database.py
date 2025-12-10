from sqlalchemy import create_engine, Column, String, DateTime, Text, Integer
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from sqlalchemy.dialects.sqlite import JSON
import json
from datetime import datetime
from typing import Optional

Base = declarative_base()


class GraphDB(Base):
    __tablename__ = "graphs"
    
    id = Column(String, primary_key=True)
    name = Column(String, nullable=False)
    nodes = Column(JSON, nullable=False)
    edges = Column(JSON, nullable=False)
    start_node = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.now)


class RunDB(Base):
    __tablename__ = "runs"
    
    id = Column(String, primary_key=True)
    graph_id = Column(String, nullable=False)
    status = Column(String, nullable=False)
    current_node = Column(String, nullable=True)
    state = Column(JSON, nullable=False)
    logs = Column(JSON, nullable=False)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now)


class DatabaseManager:
    def __init__(self, database_url: str = "sqlite:///./workflow_engine.db"):
        self.engine = create_engine(database_url)
        self.SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=self.engine)
        Base.metadata.create_all(bind=self.engine)
    
    def get_session(self):
        return self.SessionLocal()
    
    def save_graph(self, graph_data: dict) -> str:
        """Save a graph to the database"""
        session = self.get_session()
        try:
            graph = GraphDB(
                id=graph_data["id"],
                name=graph_data["name"],
                nodes=graph_data["nodes"],
                edges=graph_data["edges"],
                start_node=graph_data["start_node"]
            )
            session.merge(graph)  # merge allows updating existing records
            session.commit()
            return graph.id
        finally:
            session.close()
    
    def get_graph(self, graph_id: str) -> Optional[dict]:
        """Get a graph from the database"""
        session = self.get_session()
        try:
            graph = session.query(GraphDB).filter(GraphDB.id == graph_id).first()
            if graph:
                return {
                    "id": graph.id,
                    "name": graph.name,
                    "nodes": graph.nodes,
                    "edges": graph.edges,
                    "start_node": graph.start_node
                }
            return None
        finally:
            session.close()
    
    def save_run(self, run_data: dict) -> str:
        """Save a run to the database"""
        session = self.get_session()
        try:
            run = RunDB(
                id=run_data["id"],
                graph_id=run_data["graph_id"],
                status=run_data["status"],
                current_node=run_data.get("current_node"),
                state=run_data["state"],
                logs=run_data["logs"],
                updated_at=run_data.get("updated_at", datetime.now())
            )
            session.merge(run)
            session.commit()
            return run.id
        finally:
            session.close()
    
    def get_run(self, run_id: str) -> Optional[dict]:
        """Get a run from the database"""
        session = self.get_session()
        try:
            run = session.query(RunDB).filter(RunDB.id == run_id).first()
            if run:
                return {
                    "id": run.id,
                    "graph_id": run.graph_id,
                    "status": run.status,
                    "current_node": run.current_node,
                    "state": run.state,
                    "logs": run.logs,
                    "created_at": run.created_at.isoformat(),
                    "updated_at": run.updated_at.isoformat()
                }
            return None
        finally:
            session.close()
    
    def list_graphs(self) -> list:
        """List all graphs"""
        session = self.get_session()
        try:
            graphs = session.query(GraphDB).all()
            return [{"id": g.id, "name": g.name, "created_at": g.created_at.isoformat()} for g in graphs]
        finally:
            session.close()
    
    def list_runs(self, graph_id: Optional[str] = None) -> list:
        """List runs, optionally filtered by graph_id"""
        session = self.get_session()
        try:
            query = session.query(RunDB)
            if graph_id:
                query = query.filter(RunDB.graph_id == graph_id)
            runs = query.all()
            return [
                {
                    "id": r.id,
                    "graph_id": r.graph_id,
                    "status": r.status,
                    "current_node": r.current_node,
                    "created_at": r.created_at.isoformat(),
                    "updated_at": r.updated_at.isoformat()
                }
                for r in runs
            ]
        finally:
            session.close()


# Global database instance
db_manager = DatabaseManager()

"""LangGraph topology.

The graph runs synchronously in a worker thread with PostgresSaver rather than AsyncPostgresSaver: psycopg's async mode
cannot use the Windows ProactorEventLoop that uvicorn selects, and a thread also gives N4 ‖ N5 real parallel LLM calls.
"""
from __future__ import annotations

import threading
from typing import Any, Optional

from langgraph.checkpoint.postgres import PostgresSaver
from langgraph.graph import END, START, StateGraph
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

from app.agent.nodes import analysis, context_router, respond, writer
from app.agent.state import InvestigationGraphState
from app.core.config import get_settings

_lock = threading.Lock()
_graph: Optional[Any] = None
_pool: Optional[ConnectionPool] = None
_saver: Optional[PostgresSaver] = None


def build_graph(checkpointer: Any):
    g = StateGraph(InvestigationGraphState)
    g.add_node("load_context", context_router.load_context)
    g.add_node("router", context_router.route)
    g.add_node("intake", analysis.intake)
    g.add_node("write_intake", writer.write_intake)
    g.add_node("causal", analysis.causal)
    g.add_node("write_causal", writer.write_causal)
    g.add_node("gaps", analysis.gaps)
    g.add_node("capa", analysis.capa)
    g.add_node("editor", analysis.editor)
    g.add_node("evidence", analysis.evidence)
    g.add_node("explain", analysis.explain)
    g.add_node("write_final", writer.write_final)
    g.add_node("respond", respond.respond)

    g.add_edge(START, "load_context")
    g.add_edge("load_context", "router")
    g.add_conditional_edges("router", context_router.after_router,
                            ["intake", "editor", "evidence", "causal", "gaps", "capa", "explain", "respond"])
    g.add_edge("intake", "write_intake")
    g.add_conditional_edges("write_intake", respond.gate_causal, ["causal", "respond"])
    g.add_edge("causal", "write_causal")
    g.add_conditional_edges("write_causal", respond.gate_fanout, ["gaps", "capa", "respond"])
    g.add_edge("gaps", "write_final")   # N4 ‖ N5 finish in one superstep; the writer runs once after both
    g.add_edge("capa", "write_final")
    g.add_edge("editor", "write_final")
    g.add_edge("evidence", "gaps")
    g.add_edge("explain", "respond")
    g.add_edge("write_final", "respond")
    g.add_edge("respond", END)
    return g.compile(checkpointer=checkpointer)


def get_saver() -> PostgresSaver:
    global _pool, _saver
    if _saver is None:
        _pool = ConnectionPool(get_settings().psycopg_dsn, min_size=1, max_size=6, open=True,
                               kwargs={"autocommit": True, "prepare_threshold": 0, "row_factory": dict_row})
        _saver = PostgresSaver(_pool)
    return _saver


def get_graph():
    global _graph
    with _lock:
        if _graph is None:
            _graph = build_graph(get_saver())
    return _graph


def delete_thread(thread_id: str) -> None:
    get_saver().delete_thread(thread_id)


def shutdown() -> None:
    global _graph, _pool, _saver
    if _pool is not None:
        _pool.close()
    _graph, _pool, _saver = None, None, None

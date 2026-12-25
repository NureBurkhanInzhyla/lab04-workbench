"""Команда агентів ЛР 3 + вузол контексту з бази знань ЛР 2."""
 
import os
from collections.abc import Callable
 
from google.adk import Context, Workflow
from google.adk.models import Gemini
from google.adk.models.base_llm import BaseLlm
from google.adk.workflow import JoinNode
from google.genai import types
 
from .agents import build_agents
from .nodes import format_check, gate, intake, publish, reject
 
MODEL = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")
 
KbSearch = Callable[[str], str]
 
 
def build_workflow(model: BaseLlm | str, kb_search: KbSearch | None = None) -> Workflow:
    a = build_agents(model)
    reviews = JoinNode(name="reviews")      # чекає на обидві паралельні гілки
 
    def retrieve_context(ctx: Context, node_input):
        """Отримання контексту з бази знань ЛР2."""
        request = ctx.state.get("request", "")
        ctx.state["kb_context"] = (
            kb_search(request)
            if kb_search
            else "NOT_FOUND: no knowledge base"
        )
        return node_input
 
    return Workflow(
        name="story_team",
        max_concurrency=2,
        edges=[
            ("START", intake),
            (intake, {"ok": retrieve_context, "reject": reject}),
            (retrieve_context, a["data_modeler"]),
            (a["data_modeler"], format_check),
            (format_check, {
                "ok": (a["normalization_checker"], a["index_advisor"]),
                "fix": a["data_modeler"],
            }),
            (a["normalization_checker"], reviews),
            (a["index_advisor"], reviews),
            (reviews, a["db_reviewer"], gate),
            (gate, {
                "revise": a["data_modeler"],
                "publish": publish,
            }),
        ],
    )
 
 
def gemini() -> Gemini:
    return Gemini(model=MODEL, retry_options=types.HttpRetryOptions(attempts=3))


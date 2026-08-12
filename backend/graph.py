"""
LangGraph workflow: Voice Note → AI Song Generator.

Execution flow:
  upload_node → transcription_agent → lyrics_agent → suno_music_agent
  → mixing_agent → cover_art_agent → output_node
"""

from typing import Literal

from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver

from models.state import SongGenerationState
from agents.upload_node import upload_node
from agents.transcription_agent import transcription_agent
from agents.lyrics_agent import lyrics_agent
from agents.suno_music_agent import suno_music_agent
from agents.mixing_agent import mixing_agent
from agents.cover_art_agent import cover_art_agent
from utils.logger import get_logger

logger = get_logger(__name__)


def _after_upload(state: SongGenerationState) -> Literal["transcription_agent", "output_node"]:
    """Route after upload_node: continue to transcription or to output on error."""
    if state.get("error"):
        return "output_node"
    return "transcription_agent"


def _after_transcription(state: SongGenerationState) -> Literal["lyrics_agent", "output_node"]:
    """Route after transcription_agent."""
    if state.get("error"):
        return "output_node"
    return "lyrics_agent"


def _after_lyrics(state: SongGenerationState) -> Literal["suno_music_agent", "output_node"]:
    """Route after lyrics_agent."""
    if state.get("error"):
        return "output_node"
    return "suno_music_agent"


def _after_suno(state: SongGenerationState) -> Literal["mixing_agent", "output_node"]:
    """Route after suno_music_agent."""
    if state.get("error"):
        return "output_node"
    return "mixing_agent"


def _after_mixing(state: SongGenerationState) -> Literal["cover_art_agent", "output_node"]:
    """Route after mixing_agent."""
    if state.get("error"):
        return "output_node"
    return "cover_art_agent"


def _after_cover_art(state: SongGenerationState) -> Literal["output_node"]:
    """Route after cover_art_agent: always go to output_node."""
    return "output_node"


def output_node(state: SongGenerationState) -> dict:
    """
    Final node: write lyrics.txt to output folder and return (no state update).
    State is already complete with audio_file, transcript, lyrics, instrumental,
    final_song, cover_art as produced by the agents.
    """
    from pathlib import Path

    from utils.file_utils import get_output_path

    step_name = "output_node"
    logger.info("[%s] Step started", step_name)
    job_id = state.get("job_id")
    lyrics = state.get("lyrics")
    if job_id and lyrics:
        lyrics_path = get_output_path(job_id, "lyrics.txt")
        Path(lyrics_path).write_text(lyrics, encoding="utf-8")
        logger.info("[%s] Step completed | wrote lyrics to %s", step_name, lyrics_path)
    else:
        logger.info("[%s] Step completed | no lyrics to write", step_name)
    return {}


def build_graph():
    """
    Build and compile the LangGraph StateGraph.
    Flow: upload_node → transcription_agent → lyrics_agent → suno_music_agent
          → mixing_agent → cover_art_agent → output_node → END
    """
    workflow = StateGraph(SongGenerationState)

    workflow.add_node("upload_node", upload_node)
    workflow.add_node("transcription_agent", transcription_agent)
    workflow.add_node("lyrics_agent", lyrics_agent)
    workflow.add_node("suno_music_agent", suno_music_agent)
    workflow.add_node("mixing_agent", mixing_agent)
    workflow.add_node("cover_art_agent", cover_art_agent)
    workflow.add_node("output_node", output_node)

    workflow.set_entry_point("upload_node")
    workflow.add_conditional_edges("upload_node", _after_upload)
    workflow.add_conditional_edges("transcription_agent", _after_transcription)
    workflow.add_conditional_edges("lyrics_agent", _after_lyrics)
    workflow.add_conditional_edges("suno_music_agent", _after_suno)
    workflow.add_conditional_edges("mixing_agent", _after_mixing)
    workflow.add_conditional_edges("cover_art_agent", _after_cover_art)
    workflow.add_edge("output_node", END)

    memory = MemorySaver()
    compiled = workflow.compile(checkpointer=memory)
    logger.info("LangGraph compiled successfully")
    return compiled


_app_graph = None


def get_graph():
    """Return the compiled LangGraph workflow (singleton)."""
    global _app_graph
    if _app_graph is None:
        _app_graph = build_graph()
    return _app_graph


if __name__ == "__main__":
    """
    Run the graph (executable from graph.py).
    Usage: from backend directory: python graph.py
    This verifies the graph compiles and optionally runs a dry invocation.
    """
    import asyncio
    import sys

    log = get_logger(__name__)
    log.info("Building graph...")
    graph = build_graph()
    log.info("Graph built successfully. Nodes: upload_node → transcription_agent → lyrics_agent → suno_music_agent → mixing_agent → cover_art_agent → output_node")

    if len(sys.argv) > 1 and sys.argv[1] == "--run":
        # Minimal state to test flow; will fail at transcription without real file/API
        test_state = {
            "audio_file": "",  # no file
            "job_id": "test-job",
        }
        async def run():
            result = await graph.ainvoke(test_state, config={"configurable": {"thread_id": "test"}})
            log.info("Invoke result keys: %s", list(result.keys()))
            return result
        asyncio.run(run())
    else:
        log.info("Skipping invoke. Pass --run to invoke with dummy state (will fail at transcription).")

"""Task 9, as a runnable MCP server.

The notebook builds this server inline but leaves `mcp.run()` commented so it
can run top to bottom. This file is the same server, ready to launch for real:

    uv run python semantic/mcp/mcp_server.py        # starts a stdio MCP server

It exposes two tools over MCP:
  - get_schema_context()  -> the semantic layer (what each table/column MEANS)
  - run_sql(query)        -> a read-only query against the wellness-tracking DB

Point any MCP client at it (see mcp_client_demo.py), or an MCP-capable app.
Needs mcp 1.x (the FastMCP API); pyproject pins mcp>=1.2,<2.
"""

import sys
import json
import sqlite3
import os
from pathlib import Path

HERE = Path(__file__).resolve().parent     # .../semantic/mcp
ROOT = HERE.parent.parent                  # the 08_... session root
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(HERE.parent))       # .../semantic, so `models` imports

from sqlalchemy import create_engine
from mcp.server.fastmcp import FastMCP

from models.concepts import registry
from models.wellness_tracking import (  # importing registers them on the base
    Member, Activity, ActivityLog, SessionMember, EnergyBalance, CoachingSession,
)
from semantido import SemanticDeclarativeBase
from semantido.exporters import to_markdown

# ---- Task 8: build the semantic layer from the annotated models ----
registry.validate()
layer = SemanticDeclarativeBase.sync_semantic_layer(concept_registry=registry)

DB = os.environ.get("WELLNESS_DB", str(ROOT / "data" / "wellness_tracking.db"))
engine = create_engine(f"sqlite:///{DB}")
SemanticDeclarativeBase.metadata.create_all(engine)  # schema from the annotated models


def seed_db(db_path: str) -> None:
    """A tiny deterministic fixture that triggers the three documented traps:
    bridge fan-out (session_members), sign/direction (BURN vs INTAKE), and
    amount ambiguity (daily balance != summed logs). Idempotent."""
    con = sqlite3.connect(db_path)
    try:
        if con.execute("SELECT COUNT(*) FROM members").fetchone()[0]:
            return  # already seeded
        con.executescript(
            """
            INSERT INTO members(member_id,health_id,display_name,activity_level,region,is_coach) VALUES
              (1,'usr_a','Alice','ACTIVE','GB',0),(2,'usr_b','Bob','ACTIVE','GB',0),(3,'usr_c','Carol','ATHLETE','GB',1);
            INSERT INTO activities(activity_id,activity_code,activity_category,met_code,energy_unit) VALUES
              (1,'EX-RUN-001','CARDIO','12.0','KCAL'),(2,'FD-OAT-220','NUTRITION',NULL,'KCAL');
            INSERT INTO activity_logs(log_id,session_uid,activity_id,logged_at,session_date,energy_amount,direction,entry_type,device_synced,source_app,created_at) VALUES
              (1,'s1',1,'2026-01-01 08:00','2026-01-01',500,'BURN','N',1,'WATCH','2026-01-01 08:00'),
              (2,'s2',1,'2026-01-02 08:00','2026-01-02',300,'BURN','N',1,'WATCH','2026-01-02 08:00'),
              (3,'s3',2,'2026-01-02 12:00','2026-01-02',250,'INTAKE','N',0,'MANUAL','2026-01-02 12:00');
            -- fan-out: Alice OWNS s1 (Bob joins, Carol coaches); Bob OWNS s2 (Alice joins); Alice OWNS the meal s3
            INSERT INTO session_members(session_member_id,log_id,member_id,role) VALUES
              (1,1,1,'OWNER'),(2,1,2,'PARTICIPANT'),(3,1,3,'COACH'),(4,2,2,'OWNER'),(5,2,1,'PARTICIPANT'),(6,3,1,'OWNER');
            -- Alice's daily balance is measured against a maintenance goal, so it is NOT intake-minus-burn
            INSERT INTO energy_balances(balance_id,member_id,balance_date,net_energy,balance_unit,balance_source,updated_at) VALUES
              (1,1,'2026-01-02',-180,'KCAL','CALC','2026-01-02 23:59');
            """
        )
        con.commit()
    finally:
        con.close()


seed_db(DB)

# ---- Task 9: the MCP server ----
mcp = FastMCP("wellness-tracking-semantics")


@mcp.tool()
def get_schema_context() -> str:
    """Return the semantic layer: what each table and column MEANS, plus the business rules."""
    return to_markdown(layer)


@mcp.tool()
def run_sql(query: str) -> str:
    """Run a read-only SQL query against the wellness-tracking database."""
    with sqlite3.connect(DB) as con:
        return json.dumps(con.execute(query).fetchall()[:50])


if __name__ == "__main__":
    mcp.run()  # stdio transport; a client connects over stdin/stdout

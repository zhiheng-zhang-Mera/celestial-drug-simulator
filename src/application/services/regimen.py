"""Application-facing operations for regimen."""
from src.backend.evidence.source_scope import compare
from src.backend.interactions import pair_research
from src.backend.interactions.combination import summarize
from src.backend.mechanisms.action_chain import RELATIONS, STAGES, build_chains, describe, read_annotations
from src.backend.pharmacokinetics import time_course
from src.backend.physiology.system_relations import SYSTEM_STAGES, describe_systems, system_view
from src.backend.reports import report_model
from src.backend.scenarios import records
from src.backend.simulation.dose_events import ACTIONS, ORIGINS, calendar_bounds, parse_events
from src.backend.simulation.engine import simulate
from src.backend.simulation.preflight import inspect_inputs
from src.backend.tissues import tissue_research
from src.backend.validation import external_comparison
from src.infrastructure.persistence.repositories import scenario_dialog as scenario_dialog_store


def scenario_dialog_get_scenario(session, parameters):
    return session.one(scenario_dialog_store.get_scenario, parameters)


def scenario_dialog_insert_scenario(session, parameters):
    return session.insert(scenario_dialog_store.insert_scenario, parameters)


def scenario_dialog_scenarios(session):
    return session.rows(scenario_dialog_store.scenarios)


def prepare_scenarios(session):
    session.perform(records.prepare)

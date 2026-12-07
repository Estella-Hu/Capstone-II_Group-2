"""Shared, explicit instructions for the fresh single-turn comparison."""
from functools import wraps

POLICY = """SINGLE-TURN EVALUATION POLICY
The user's question is complete and there will be no follow-up user turn.
Do not ask clarification questions, offer choices requiring a reply, or request
permission or confirmation before retrieving data or running the analysis.
Inspect the provided local tables to resolve uncertainty. When a choice remains
necessary, make a reasonable assumption consistent with the question and data,
state it briefly, and proceed to the final answer in this turn. Follow the
question's explicit definitions, scope, rounding and requested answer format.
Use the available tools to compute data-dependent results. Do not invent data,
columns or calculated values. If the data cannot support an answer after
inspection, explain the limitation rather than asking the user to continue.
"""


def install():
    from pneuma_seeker.services.core.conductor.prompt_factory import ConductorPromptFactory
    original = ConductorPromptFactory.get_sys_prompt
    if getattr(original, '_single_turn_policy', False):
        return

    @wraps(original)
    def prompt(self):
        return original(self) + '\n\n' + POLICY
    prompt._single_turn_policy = True
    ConductorPromptFactory.get_sys_prompt = prompt

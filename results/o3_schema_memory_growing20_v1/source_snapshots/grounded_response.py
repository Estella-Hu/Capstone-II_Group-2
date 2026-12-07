"""Ground final numeric answers in the successful execution output."""
import re
from decimal import Decimal
from functools import wraps


def numbers(text):
    return {Decimal(match.replace(",", "")) for match in re.findall(
        r"(?<![\w.])-?\d[\d,]*(?:\.\d+)?", text
    )}


def execution_output(messages):
    # Ignore proposed scripts and older results after an execution error.
    result = None
    for message in messages:
        if message["role"] != "user":
            continue
        text = message["content"]
        marker = "Executed S, which resulted in this output: "
        if text.startswith(marker):
            result = text[len(marker):]
        elif text.startswith("Error during script (S) execution:"):
            result = None
    return result


def guard_response(response, output, user_message):
    if output is None:
        return response
    # Unsupported numbers trigger a deterministic fallback, with no extra LLM call.
    if numbers(response) - (numbers(output) | numbers(user_message)):
        return "The executed calculation returned:\n\n```text\n" + output + "\n```"
    return response


def install_grounded_response():
    from pneuma_seeker.services.core.action_set.impl.user_facing_communication import UserFacingCommunication
    if getattr(UserFacingCommunication.execute, "_capstone_grounded", False):
        return
    original = UserFacingCommunication.execute

    @wraps(original)
    def execute(self, input):
        if input.get("plan_mode"):
            return original(self, input)
        output = execution_output(input.get("planning_messages") or [])
        response = original(self, input)
        return guard_response(response, output, input.get("user_message", ""))

    execute._capstone_grounded = True
    UserFacingCommunication.execute = execute

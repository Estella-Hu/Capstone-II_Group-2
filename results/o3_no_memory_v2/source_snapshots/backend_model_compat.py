"""Keep upstream Chat Completions compatible with OpenAI 5 reasoning models."""
import os
from functools import wraps


def compatible_create(create):
    @wraps(create)
    def call(*args, **kwargs):
        model_prefix = os.getenv("EXPERIMENT_REASONING_MODEL_PREFIX")
        if model_prefix and str(kwargs.get("model", "")).startswith(model_prefix):
            # Upstream supplies temperature=0 and seed=42 unconditionally.
            # OpenAI 5 reasoning requests use the model's supported defaults.
            kwargs.pop("temperature", None)
            kwargs.pop("seed", None)
        return create(*args, **kwargs)
    return call


def install_model_compatibility():
    from pneuma_seeker.services.language_model.impl.openai_llm import OpenAILLM
    original = OpenAILLM.__init__
    if getattr(original, "_team_model_compat", False):
        return

    @wraps(original)
    def initialize(self, *args, **kwargs):
        original(self, *args, **kwargs)
        self.client.chat.completions.create = compatible_create(
            self.client.chat.completions.create
        )
    initialize._team_model_compat = True
    OpenAILLM.__init__ = initialize

import importlib

__all__ = [
    "render_advisor_card",
    "render_session_card",
    "render_return_card",
    "render_fork_card",
    "render_subagent_card",
]

_EXPORTS = {
    "render_advisor_card": ".advisor_card",
    "render_session_card": ".session_card",
    "render_return_card": ".session_card",
    "render_fork_card": ".fork_card",
    "render_subagent_card": ".subagent_card",
}


def __getattr__(name: str):
    mod_name = _EXPORTS.get(name)
    if mod_name is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    mod = importlib.import_module(mod_name, __name__)
    return getattr(mod, name)

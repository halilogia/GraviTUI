import importlib

__all__ = [
    "WindowBar",
    "HeaderBar",
    "FlowCanvas",
    "SessionLogView",
    "StatusPrompt",
]

_EXPORTS = {
    "WindowBar": ".window_bar",
    "HeaderBar": ".header_bar",
    "FlowCanvas": ".flow_canvas",
    "SessionLogView": ".session_log_view",
    "StatusPrompt": ".status_prompt",
}


def __getattr__(name: str):
    mod_name = _EXPORTS.get(name)
    if mod_name is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    mod = importlib.import_module(mod_name, __name__)
    return getattr(mod, name)

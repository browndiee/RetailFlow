"""Record the real suite outcome, without collecting individual test data."""

from src.utils.journal import record


def pytest_sessionfinish(session, exitstatus):
    reporter = session.config.pluginmanager.get_plugin("terminalreporter")
    if reporter:
        counts = {
            k: len(reporter.stats.get(k, []))
            for k in ("passed", "failed", "error", "skipped", "xfailed", "xpassed")
        }
        record(
            "command",
            "python -m pytest " + " ".join(session.config.invocation_params.args),
            str(counts),
            "success" if exitstatus == 0 else "failed",
        )

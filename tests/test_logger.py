import io
import logging

import pytest

from photorand.logger import logger, setup_logger


def test_quiet_invocation_does_not_inherit_previous_verbose_output(monkeypatch: pytest.MonkeyPatch):
	sink = io.StringIO()
	console = next(handler for handler in logger.handlers if isinstance(handler, logging.StreamHandler))
	monkeypatch.setattr(console, "stream", sink)
	monkeypatch.setattr(console, "level", console.level)
	monkeypatch.setattr(logger, "level", logger.level)
	setup_logger(True)
	logger.info("requested progress")
	setup_logger(False)
	logger.info("unrequested progress")
	logger.warning("necessary warning")
	assert "requested progress" in sink.getvalue()
	assert "unrequested progress" not in sink.getvalue()
	assert "necessary warning" in sink.getvalue()

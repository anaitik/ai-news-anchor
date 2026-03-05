"""
Centralized logging setup for the news-anchor project.
All modules should import ``logger`` from here and use it for emitting
messages.  Logs are written to both the console and a persistent file
called ``news_anchor.log`` in the project root.
"""
import logging
import os

LOG_FILENAME = os.path.join(os.path.dirname(__file__), "news_anchor.log")

# create logger
logger = logging.getLogger("news_anchor")
logger.setLevel(logging.DEBUG)

# avoid adding multiple handlers if module is imported repeatedly
if not logger.handlers:
    # file handler writes everything
    fh = logging.FileHandler(LOG_FILENAME)
    fh.setLevel(logging.DEBUG)

    # console handler prints INFO+ to stdout
    ch = logging.StreamHandler()
    ch.setLevel(logging.INFO)

    fmt = logging.Formatter("%(asctime)s %(levelname)-5s %(name)s: %(message)s")
    fh.setFormatter(fmt)
    ch.setFormatter(fmt)

    logger.addHandler(fh)
    logger.addHandler(ch)

# convenience helpers
info = logger.info
debug = logger.debug
warning = logger.warning
error = logger.error

# make file path available
log_file = LOG_FILENAME

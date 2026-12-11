"""Ingestion: import a recipe from a web page.

``scraper`` fetches and reduces the page, ``agent`` extracts a draft recipe from
it (Claude, or the offline heuristic extractor), ``normalize`` turns the draft's
free-text values into stored ones, and ``service`` ties them together.

``router`` is imported from ``ingestion.routes`` by ``app.py`` rather than
re-exported here, so the pure modules stay importable without a database.
"""

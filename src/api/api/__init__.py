"""API: the research-mode ingress. A dataset upload is stored by content hash, prepared with the
generator's `prepare` in-process, and registered in Postgres; the same service lists runs and
serves the runs page (MS2 spec section 12)."""

API_VERSION = "0.1.0"

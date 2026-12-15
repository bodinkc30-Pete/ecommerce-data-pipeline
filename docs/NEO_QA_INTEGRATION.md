# NEO QA integration candidate

Central reusable workflow and gate source pinned to b2e22066be52edfd3610a0cce9703a9dfca82e26. Existing CI jobs unchanged; final gate evaluates GitHub needs results for test, locked-engineering, benchmark-smoke. The locked-engineering matrix is evaluated by GitHub's aggregate needs result; both Python 3.12 and 3.14 job results will also be verified separately in the pilot evidence.

This is a CI aggregation check only, not security certification, provenance, runtime certification or deployment approval. No required status check configured. Review before merge.

---
name: investigate-invoice
description: Investigate one INV-number hold against the Enterprise Copilot synthetic exception mart and policy index. Use for AP evidence review, not payment or approval.
---

From the Copilot repository root, use the bootstrapped local dataset only.
If the user supplies multiple IDs or none, ask for one. Validate INV- followed by digits.
Run `.venv/bin/python -m agents.investigate INV-10492` substituting only the validated ID.
If setup is missing, explain the README bootstrap step; do not reseed an existing database.
Use the default offline mode. No external provider, credentials or ERP export is needed.

Report the recorded exception separately from the policy excerpt. Cite the mart, file and trace ID.
An empty lookup is not proof of payment. A PO number alone does not establish a match.
Identify the next evidence AP should check, flag conflicting records, and stop at human review.
Never change a hold or create, approve or send a draft.

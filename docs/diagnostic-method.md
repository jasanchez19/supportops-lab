# Diagnostic method

The playbooks model a support habit: collect the cheapest safe evidence first, identify the failed
boundary, and stop before a risky or unauthorized action.

## Checks and observations

A check contains:

- A technician instruction
- The observation key to record
- The expected value
- A failure action
- A handoff or recovery note

The instruction and observation stay separate. A playbook cannot mark its own instruction as evidence.

## Failure actions

`continue` preserves the failure and gathers the next observation. The wireless example uses this to
compare failed name resolution with successful direct-IP reachability.

`stop` blocks the remaining steps. Disk cleanup stops when backup evidence is missing; identity work
stops when the requester cannot be verified.

`escalate` stops and names the failed boundary. The HTTP 502 example escalates when the edge is healthy
but the upstream is not. The phishing example escalates after evidence of link interaction.

## Missing evidence

An absent observation produces `incomplete`, not `failed`. The next action is the instruction for the
missing check. This avoids treating a blank field as proof that a system is unhealthy or safe.

## Scope boundary

The included playbooks demonstrate decision structure. They do not execute shell commands, reset
accounts, remove files, restart services, change access, or contact another team.


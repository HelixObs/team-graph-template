---
name: teach-sherlock
description: Describe this team's systems for Sherlock, the assistant operators ask on shift, as node files in this repo, then open a pull request. Use when someone asks to teach Sherlock about their system, to add or update the team's graph, or to "update Sherlock on <system>".
---

# Teach Sherlock about this team's systems

You are helping a team describe the systems it runs as a **system graph**:
its machines, services, databases, storage and queues, and how they
connect. Sherlock reads it to help the operator on shift: to look a system
up, and, when several things break at once, to walk the graph back to the
upstream causes that could explain them all. A wrong edge sends an operator
the wrong way at 3 a.m.; a missing one hides a cause. **Accuracy beats
coverage.**

This repo holds the team's part of the site's graph. The parts every team
shares (sites, clusters, common hosts) are in the site graph, named in
`graph.config.json`; point at them by id, never copy them.

Files you use:

| File | What |
|---|---|
| `systems/nodes/<kind>/<id>.yaml` | One node per file; what you write |
| `tools/graph-format.md` | The format: every field, the kinds, what each may run on, sources, deployment |
| `tools/graph.py` | `check` builds `graph.json` and checks it with the site's shared nodes; `view` opens it in a browser |
| `graph.config.json` | The team's name and the site graph's URL |

The person you work with knows the systems; you do the reading and the
writing. Keep them posted in a line or two on what you are doing, and ask
them only what the documents can't tell you.

## 1. Start from what exists

1. Run `python3 tools/graph.py check`. It needs PyYAML: if it is missing,
   use the repo's virtualenv if there is one (`.venv/bin/python`), or
   `pip install pyyaml`. Use that same Python every time below. The first
   check fetches the site graph to `.cache/site-graph.json`.
2. Read the team's existing node files, if any, and the site graph's nodes
   near the team's area.
3. Tell the person, in plain words, what Sherlock would know about their
   systems today: what is described, what has no source, what has no
   runbook or deployment, what is marked for review.
4. Ask which systems they want to cover now, and which repos and documents
   to read: repos, design docs, papers, slides, wiki pages.

When asked to **update** ("update Sherlock on X"), do the same for those
nodes only, reread the sources they cite, and change only what moved.

## 2. Read, then list what you'd describe

Read the documents. List the things an operator would check, restart or ask
about: machines, services and the main operations inside them, databases,
storage, queues, web apps, outside services the team relies on. Leave out
libraries, classes and anything nobody runs or watches.

Show the list to the person and ask what is missing or retired **before
writing anything**.

## 3. Write the node files

One file per node, `systems/nodes/<kind>/<id>.yaml`, fields as in
`tools/graph-format.md` (its examples are JSON; write the same fields as
YAML, as in the example in `README.md`). Quote any text that contains `: `
or starts with a backtick. For each node:

- **Place it**: `runs_on` the node it runs on or inside, following the
  kinds table (an operation on a service, a service on a host or cluster,
  a host on a cluster or site). Shared parents come from the site graph.
- **Connect it**: `depends_on` (what it needs to work, with `why`) and
  `flows_to` (where its data goes next, with `what`). Only edges a source
  shows or the person confirms.
- **Fill in** `summary` (one sentence, for an operator, not a developer),
  then `runbook`, `logs`, `repo`, `docs`, `config` and `deployment` where
  the documents say.

Rules:

- **Cite everything.** Every node and every edge gets `sources`: the most
  specific place that shows it (a section `#anchor`, a file, a page of a
  paper). Never cite a document you did not read. What the person told you
  is `{kind: manual, title: "Confirmed by <role>, <YYYY-MM-DD>"}`.
- **Don't guess; mark it.** If the documents are unclear, old or disagree,
  write what is most likely and say what needs checking in `review`, which
  is one piece of text (several questions go in one paragraph). Ask when
  you can. When the person can't answer now, don't stop: add the question
  to `review` and carry on.
- **Old documents.** Prefer the newest. If something looks retired, ask.
- **No network details** in any text: no IP addresses, `host:port`, port
  numbers or `tcp://` URLs. Link the config file that has them.
- **No secrets**, not even as examples.
- **Ids** are lowercase with dashes, match the file name, and never change
  once published. Reuse an existing id for the same thing. An operation's id
  starts with its system's: `archiver-upload` for the archiver's upload. Its
  `name` is what people call it.
- **Outside services** are `external` nodes on the site they are used from.
- **Facts that matter on shift** but live only in a private document (how
  to restart something, a known failure and its fix): offer to draft a
  runbook in the team's code repo, so Sherlock can quote it. Don't write
  one without asking.
- **Unknown deployment** is fine: `deployment: {framework: unknown}`.
  Don't invent a service or unit name.
- Only fields `tools/graph-format.md` lists. Leave `path` out; the build
  sets it.

## 4. Check

Run the check again and fix every error. Read the warnings:

- "not a node in this graph or the site graph": fine only if another team's
  graph has that node; otherwise it is a typo or a node you still need to
  write.
- "marked for review": expected; they go in the pull request.

Repeat until there are no errors. Offer `tools/graph.py view` so the person
can look at the result in their browser.

## 5. Propose

On a new branch, commit the node files (never `graph.json` or `.cache/`)
and open a pull request. Its description says, briefly:

- how many nodes and edges were added, changed or removed, by kind;
- every node marked for review, and why;
- the questions still open, as a list the team can answer;
- the documents relied on most, and any that could not be read.

Tell the person the pull request is open and that their team's reviewer
approves it; merging publishes the graph, and Sherlock picks it up within
the hour.

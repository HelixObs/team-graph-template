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
| `graph.config.json` | The team's name, the site graph's URL, the site's knowledge base (`kb_repo`) and the team's runbook folder (`runbook_base`), if they have them |
| `sherlock-kit.yaml` | What the team decided about the kit's output: which of its nodes are theirs, what to leave out |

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
   to read: repos, design docs, papers, slides, wiki pages. Ask where their
   runbooks live: if they keep one folder per operation in a GitHub repo,
   set `runbook_base` in `graph.config.json` to that folder, so the kit links
   each operation to its runbook without guessing.

When asked to **update** ("update Sherlock on X"), do the same for those
nodes only, reread the sources they cite, and change only what moved.

## 1b. Offer a study of the code (optional)

For a team whose systems live in code repos, offer this before reading:
"Want me to study your repos with sherlock-kit first? It finds the services,
queues, databases and the connections between them from the code, and asks
you what the code can't show. It takes longer, about an hour a repo." Skip
it if they say no, or if the systems are mostly hardware or hand-run.

1. Check `sherlock-kit --help` works. If not, install it:
   `pipx install "git+https://github.com/HelixObs/sherlock.git#subdirectory=kit"`.
   If that is refused, the person needs an invitation to the HelixObs
   GitHub organisation from whoever runs Sherlock; carry on without the kit.
2. Start the study from the repo's root (the kit keeps it in `.sherlock-kit/`, which is git-ignored), with the repos
   they named and any deploy repos (Ansible, compose stacks):
   `sherlock-kit init --org <org> --subsystem <team> --repos <a,b> --deploy-repos <c> --into .`
3. Work through it: `sherlock-kit next` prints a
   task with `instructions` and `context`; do it by reading the code, then
   `sherlock-kit submit <task id> <result.json>`.
   Fix what a submit refuses. An `ask_human` task is a question for the
   person: ask it in plain words, then
   `sherlock-kit answer <id> "<their answer>"`.
   Tell the person when each repo is done. Repeat until the task is `done`.
4. Export into this repo: `sherlock-kit export --into .`
   It writes the kit's nodes, each marked for review, and prints a report.
   Go through it with the person, asking as in "How to ask the person"
   below:
   - `suggest_same`: kit nodes that may be one the team or the site already
     has. For each pair, look at both sides first (where each runs, its
     deployment, the code or page it cites) and make your call. Record yes as `<kit id>: <their id>` under `same`, and no as
     `[<kit id>, <their id>]` under `different`, in `sherlock-kit.yaml`.
     Export again after, and repeat: each round of answers can surface new
     suggestions, until there are none.
   - `added_to`: the team's own nodes the kit added edges or fields to, with
     a note saying what. Keep what is right; for what is not, remove it and
     add it under `drop_edge` (`{node, field, target}`) so a rerun leaves it out.
   - `runbooks_from_base`: nodes the kit linked to the runbook folder named
     after them under `runbook_base`. Check them with the rest.
   - `suggest_links`: candidate runbook and restart pages whose title or
     heading names the system, from the wiki, READMEs and playbooks. Ask
     which is right; set `runbook`, or `deployment.start`, to it. When none
     fits, add `{node, field}` under `no_link` in `sherlock-kit.yaml`, so the
     next export doesn't ask again. Don't write a runbook if one exists.
5. Keep everything the kit finds, every queue and path included: you never
   know who will ask. Drop a node (`drop_node`) only when it is wrong,
   retired, or the same thing as another node.
6. Do the first pass below, then export again.

A node the kit wrote keeps the note "Generated by sherlock-kit; check
before merging." until a person has checked it: replace the note with the
open questions, or remove it. The kit may rewrite or delete a node that
still has its note; it never changes what a person has checked.

### How to ask the person

A study raises hundreds of questions. The person's time goes on the ones
only they can answer, so do the work first and ask for confirmation, not
for analysis:

1. **Look before asking.** For each item, read what the kit and the
   documents say (both sides of a pair, the code a node cites) and make a
   call with a one-line reason.
2. **Sort by how sure you are.** Clear yes, clear no, and "your call".
   Show the clear groups as short lists with an example or two and the
   reason they share; show "your call" as a table:

   | Kit node | Their node | My call | Why |
   |---|---|---|---|
   | `ingest-db-backup` | `ingest-db` | different | a backup job, not the database |
   | `web-frontend` | `portal` | ? | same host and unit name, but different repos |

3. **Ask once for the clear groups**: "Record the clear ones as proposed,
   so you only answer the table?" Then the person answers only what you
   couldn't settle. Use a multiple-choice question when your tool has one.
4. **Group the rest.** For the first pass, one row per group (what it is,
   how many, your proposal), not one question per node.
5. **Don't guess what only the person knows.** Where something lives, or
   whether it is still used: leave it open and ask in plain words. Record
   the answer as a `manual` source.
6. **Work in rounds.** Apply the answers, export, and bring only what is
   new. Say so plainly when a later look shows one of your earlier calls
   was wrong, and fix it.

### First pass over the kit's nodes

The check catches broken references, not a misleading graph. After each
export, go through every one of the kit's nodes (list and group them with a
small script; don't sample) for the problems below, in this order, since
each step changes what the next one sees. Most come in groups: bring them
to the person as in "How to ask the person", with the members of each
group listed. Fix what breaks a rule without asking.

Compare against this repo's nodes and the site graph's
(`.cache/site-graph.json`). If `site_graph` is empty, this repo is the
whole site: compare against it alone.

1. **Network details** (a rule; fix without asking). Look in every `id`,
   `name` and `summary` for IP addresses, `host:port`, port numbers
   (`tcp :8000`, `-9100`) and `<address>` placeholders. Rewrite the text
   without them. Host names and path templates (`<site>`, `YYYY/MM/DD`,
   `{pipeline}`) are fine. A pattern search also matches times such as
   `14:00`: read each hit. An id built from an address or port
   (`queue-tcp-addr4f2c1a-9000`) gets a plain id from its name
   (`ingest-to-archive-events`), recorded as `<kit id>: <new id>` under `same`;
   the next export moves the file and repoints every edge, and `different`
   answers about the old id still hold.
2. **Files that aren't storage.** A `storage` node is a file system, an
   area of one, or an object store. Config files, pickles, lookup tables,
   credentials, `/etc/…` and `/dev/…` entries, container scratch
   directories and debug dumps are not: propose dropping them (a service's
   config file belongs in its `config` field). Propose keeping files and
   devices whose failure stops work, such as a certificate that expires or
   a RAID array a check watches; the person decides.
3. **Stand-ins for the site's own systems.** The kit labels systems it did
   not study as outside services (`ext-…`, `other-…`, "Hosts queues the
   studied code uses"). When one is a system this repo or the site graph
   already has, map it with `same`. Drop stand-ins for plumbing nobody
   would ask about (`docker images and volumes`, `ssh to <hosts>`).
4. **Duplicates the suggestions miss.** `suggest_same` compares names, so it
   misses the same place under another name: list the kit's `site`,
   `cluster` and `host` nodes next to the team's and the site's, and
   propose merges (a site's building, the swarm on its cluster). Also look
   for the same storage area mounted at different paths, databases that
   are schemas on a server the team already describes, and one scheduled
   job described twice (its pipeline config and its schedule). If the team
   models identical sites once, fold the kit's per-site nodes into it.
5. **Placement.** Every host, service, database and storage node needs
   `runs_on`. Put each storage area `part_of` the store it lives in; its
   `runs_on` is that store's host, which counts as documented. Otherwise,
   when the documents don't say where something lives, leave it unplaced
   and ask; never guess.
6. **Nodes with nothing to say.** A node with no edges in or out, no
   `runs_on` children and a one-line summary (a host list, an unexplained
   name), or any node whose summary only repeats its name ("queue X"),
   adds nothing an operator can use. Ask whether to describe it now or
   drop it.
7. **Merged text.** A merge keeps the first kit node's `name` and
   `summary`. The merged nodes are the ids that `same` in
   `sherlock-kit.yaml` maps two or more kit ids to, or maps a kit id to a
   new id. Read each and rewrite its name and summary to cover all of it.

Then run the check and read its errors and its "is not a node" warnings
(the other warnings are review notes and missing restart pages): no
errors, and no edge to a node that isn't in this graph, the site graph or
another team's graph. Export once more: the second export must report
nothing `added`, `rewritten`, `added_to` or `removed`. If it does, a
decision in `sherlock-kit.yaml` isn't taking hold; find out which before
going on. New `suggest_same` pairs are expected after a first pass (your
edited nodes now count as the team's): answer them as in step 4.

Keeping your edits:

- An edit to a node that still has the kit's note is lost at the next
  export. Replace the note with what you changed and what is still open,
  starting "First pass by <you>, <date>:" and ending "not yet checked by a
  person." The node stays marked for review, and the kit leaves it alone.
- What the person told you goes in as a source,
  `{kind: manual, title: "Confirmed by <role>, <date>"}`.
- To undo a `same`, take it out of `sherlock-kit.yaml`, restore the team's
  node from git (`git checkout -- <file>`, which removes what the kit added
  from the wrong node) and export again.
- `drop_node` never deletes a node a person has edited: delete that file
  yourself.

## 2. Read, then list what you'd describe

Read the documents. If the kit ran, start from its nodes: what it can't see
is where things run (hosts, clusters), what an operator calls them, what
each is for, and anything outside the code. List the things an operator would check, restart or ask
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

On a new branch, commit the node files, `systems/cards/` and
`sherlock-kit.yaml` if the kit ran (never `graph.json`, `.cache/` or
`.sherlock-kit/`)
and open a pull request. Its description says, briefly:

- how many nodes and edges were added, changed or removed, by kind;
- every node marked for review, and why (the kit's nodes can be counted, not listed);
- the questions still open, as a list the team can answer;
- the documents relied on most, and any that could not be read.

Tell the person the pull request is open and that their team's reviewer
approves it; merging publishes the graph, and Sherlock picks it up within
the hour.

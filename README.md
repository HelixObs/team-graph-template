# Team system graph

This repo describes the systems your team runs, as a graph Sherlock reads:
what runs where, what depends on what, where data goes next, and where the
runbook, logs and code for each part are. Sherlock merges it with the site's
shared nodes and the other teams' graphs, and uses it to answer the operator
on shift.

Most of the work is done in a conversation with your AI tool; this repo is
where the result lives and gets reviewed. Open Claude Code in this repo and
say **"Teach Sherlock about our system"**: the `teach-sherlock` skill in
`.claude/skills/` takes it from there.

Use an AI tool that works inside a clone of this repo, in your terminal
or editor, so it can read your code, run the check and open the pull
request: Claude Code, or another coding agent that reads `AGENTS.md`
(Codex, Cursor, GitHub Copilot's agent, Gemini CLI). A chat in a web
browser can't do this.

New to this? The full guide, with a quick start, is
[Teaching Sherlock about your systems](https://github.com/HelixObs/sherlock/blob/main/docs/teaching-sherlock.md)
in Sherlock's repo (ask whoever runs Sherlock for access if the link
doesn't open).

## Setting up

1. Create your repo from this template ("Use this template" on GitHub), in
   your team's GitHub org. It can be private.
2. In `graph.config.json`, set `team` to your team's name (lowercase, with
   dashes) and `site_graph` to the URL of your site's graph, which your site
   maintainer gives you.
3. If your site publishes a knowledge base for Sherlock (its wiki, as
   `kb.sqlite3`), set `kb_repo` to the repo whose releases hold it, as
   `owner/repo`; your site maintainer knows. The kit looks for runbooks
   there. Leave it empty otherwise.
4. If your runbooks live in one GitHub folder with a subfolder per operation
   (`runbooks/<operation>/README.md`), set `runbook_base` to that folder's
   address, e.g. `https://github.com/<org>/<repo>/tree/main/runbooks`. The kit
   then links each operation to the runbook named after it, and never offers
   one operation's runbook for another. Leave it empty otherwise.
5. Name your reviewers in `.github/CODEOWNERS`.
6. If the site graph is private, add a repo secret `SITE_GRAPH_TOKEN` with a
   token that can read it.
7. Merge something to `main` once, so the publish workflow creates the
   `graph` release.
8. Ask whoever runs your site's Sherlock to add your team to its team list
   (`team-graphs.txt`) with this URL, and give Sherlock read access with a
   fine-grained token for your org, as your site's guide describes:
   `https://github.com/<org>/<repo>/releases/download/graph/graph.json`

## Studying your code with the kit

The skill can also study your code repos with
[sherlock-kit](https://github.com/HelixObs/sherlock/tree/main/kit), which
finds services, queues, databases and the connections between them, and
writes them here as nodes marked for review. It needs access to the HelixObs
GitHub organisation; ask whoever runs Sherlock. The kit never changes a node
a person has checked, and `sherlock-kit.yaml` records what your team decided
about its output, so you can run it again when the code changes.

## Working on the graph

```bash
pip install pyyaml                      # once
python3 tools/graph.py check            # build graph.json and check it with the site's shared nodes
python3 tools/graph.py view             # the same, then open it in your browser
```

Each node is one file, `systems/nodes/<kind>/<id>.yaml`:

```yaml
id: ingest-host
name: Ingest host
kind: host
runs_on: shared-cluster            # a node in this graph or the site graph
summary: Receives raw data from the instrument and writes it to the ingest disk.
runbook: https://wiki.example.org/Ingest_host
sources:
  - kind: wiki
    ref: https://wiki.example.org/Ingest_host#Hardware
    title: "Wiki: Ingest host › Hardware"
depends_on:
  - target: site-network
    why: receives data over it
    sources:
      - kind: doc
        ref: https://github.com/example-org/ingest/blob/main/README.md#network
```

The kinds are `site`, `cluster`, `host`, `service`, `operation`, `database`,
`storage`, `queue`, `web-app` and `external`. The rules, in short:

- Every node and edge cites where it comes from (`sources`).
- No IP addresses, ports or `host:port` in any text; link the config file.
- No secrets, not even as examples.
- Ids are lowercase with dashes, match the file name, and never change.
  Point at the site's shared nodes by id; don't copy them.
- Not sure? Write what is most likely and say what needs checking under
  `review`.

`tools/check_graph.py` is Sherlock's checker, copied at the version named in
`graph.config.json`; Sherlock runs the same checks when it merges your graph.

## What happens on merge

The check runs on every pull request. Merging to `main` publishes
`graph.json`, and Sherlock picks it up within the hour. If a published graph
ever fails Sherlock's check, Sherlock keeps using your last good one and its
`/health` page says why.

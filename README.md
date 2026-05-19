# Localiser Light

A dependency-free, compact AU/US/UK/CA English localiser for humans and AI agents.

It is the lite standalone slice of Regionaliser: conservative spelling/vocabulary rewrites, simple evidence scoring, JSON output, and a tiny agent skill installer. It does not include the full cultural/context datasets or optional Stanza NLP layer.

## One-command install

```bash
python3 -m pip install --user git+https://github.com/z9t/localiser-light.git
```

Then, if your shell cannot find user-installed commands, add Python's user bin to your PATH:

```bash
python3 -m site --user-base
# add <that path>/bin to PATH if needed
```

Install the agent skill into Hermes, Claude, and Codex:

```bash
localiser-light install-skill --all
```

## One-shot installer

After the repo is public, this command installs the package and the agent skill:

```bash
python3 -c "$(curl -fsSL https://raw.githubusercontent.com/z9t/localiser-light/main/install.py)"
```

Override targets:

```bash
python3 -c "$(curl -fsSL https://raw.githubusercontent.com/z9t/localiser-light/main/install.py)" -- --agents hermes,claude,codex
```

## Usage

Rewrite text:

```bash
localiser-light --region au "The sidewalk color was weird near the gas station."
```

JSON for agents:

```bash
printf 'The sidewalk color was weird.' | localiser-light --region uk --json
```

Detect regional signals:

```bash
localiser-light --detect --json "I topped up my Opal card before Woolies."
```

Analyse words absent from the tiny built-in baseline:

```bash
localiser-light --analyse --json "I went to Woolies after smoko."
```

## Scope

Use this for quick, conservative localisation. Use full Regionaliser/localiser when you need:

- cultural/reference tables
- locality/sports/context banks
- custom lexicon learning
- optional Stanza named-entity protection
- Hermes plugin or MCP server

## Development

```bash
python3 -m unittest discover -s tests -q
python3 -m localiser_light.cli --region au --json "The sidewalk color was weird." | python3 -m json.tool >/dev/null
```

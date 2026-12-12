# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this
repository.

## Repository overview

A public repository of self-contained AI safety experiments. Each top-level folder is one
unit.

## Tooling

Each unit has its own `.venv/` (gitignored), built from its own `requirements.txt`, which
pins the SDK version so reruns use the same client code as the published results. Its
`README.md` has the setup and run commands. There is no repository-wide build system or
test runner.

Markdown is formatted with Prettier (`printWidth: 90`, `proseWrap: "always"`; see
`.prettierrc`).

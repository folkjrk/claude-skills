# Claude Skills

Personal Claude Code skills for reuse across machines.

## Skills

| Skill | Description |
|-------|-------------|
| `trivy-cve-scan` | Check Dockerfile (create if missing), build Docker image, run Trivy CVE scan |
| `frontend` | React 18+/19 + TypeScript best practices guide |
| `code-audit` | Staff Engineer's Audit Framework (V2) — 5-pillar React/TS code review |
| `audit-react` | Staff Engineer's Audit Framework — long-form reference for React/TS audits |
| `feature-modularization-protocol` | UFMP v3 — modularize complex React/TS features into scalable structures |
| `game-character-64` | Generate 64×64 pixel-art character spritesheets (8-direction, idle/walk/attack) for 2D games |
| `initial-project-react` | Scaffold a React 19 + React Router v7 project (FSD-inspired feature modules, TanStack Query, Virtualisation) with `run.sh` and `CLAUDE.md` |
| `go-project` | Go Modularization Protocol (GMP) v2 — scaffold/refactor/review Go + Fiber v3 backends in handler → service → repository layers, uniform response envelope, constructor injection; shared infra lives in a separate `goutil` module (contract included). Bundles `references/scaffold.md` with templates for every bootstrap file |
| `game-feature-protocol` | Unity/C# adaptation of UFMP — build/refactor game features (combat, enemies, items, dungeon, run loop) with one-way dependencies, ScriptableObject data, and the run/meta loop split. Bundles the **`unity-nodecanvas-architecture`** companion: Body/Brain design + NodeCanvas 3.x implementation (FSM/BT, typed `ActionTask<T>`/`ConditionTask<T>`/Sensor Tasks, Blackboard, roguelike save, build roadmap) — with `references/task-templates.md` and a full worked example |
| `api-contract-sync` | Excel sync sheet to agree an API contract with a partner team: Question sheet, one sheet per endpoint (request/response examples + field table compared with their OpenAPI spec: เพิ่ม / เปลี่ยน / ตัด, what they must change), value tables. Bundles `scripts/build_sync_xlsx.py` (JSON → xlsx, with cell diff) and `scripts/import_sync_xlsx.py` (hand-edited xlsx → JSON) |

## Install on a new machine

```bash
# Clone directly into Claude skills directory
git clone https://github.com/folkjrk/claude-skills.git ~/.claude/skills
```

## Update skills on current machine

```bash
cd ~/.claude/skills
git pull
```

## Sync changes back to GitHub

```bash
cd ~/.claude/skills
git add .
git commit -m "update skills"
git push
```

## Usage in Claude Code

```
/trivy-cve-scan
/frontend
/initial-project-react
/go-project
```

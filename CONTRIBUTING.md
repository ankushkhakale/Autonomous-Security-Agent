# Contributing to SENTINEL

Welcome to the SENTINEL repository. This project follows strict engineering and Git workflow standards to ensure a clean, high-quality, and reproducible codebase.

## Branch Naming Convention
Branches should be named using the following format:
`<type>/<short-description>`

Types:
- `feat/`: New features
- `fix/`: Bug fixes
- `refactor/`: Code refactoring
- `docs/`: Documentation updates
- `ci/`: CI/CD and DevOps related changes

Example: `feat/mcp-server-skeleton`

## Commit Message Convention
We use [Conventional Commits](https://www.conventionalcommits.org/).

Format: `<type>(<optional scope>): <description>`

Types:
- `feat:` A new feature
- `fix:` A bug fix
- `docs:` Documentation only changes
- `style:` Changes that do not affect the meaning of the code (white-space, formatting, etc.)
- `refactor:` A code change that neither fixes a bug nor adds a feature
- `perf:` A code change that improves performance
- `test:` Adding missing tests or correcting existing tests
- `ci:` Changes to our CI configuration files and scripts
- `chore:` Other changes that don't modify src or test files

Examples:
- `feat: implement MCP server skeleton`
- `fix: resolve MCP health check`
- `ci: establish repository engineering workflow`

## Pull Request Workflow
1. Branch off from `main`.
2. Make your changes in small, logical commits.
3. Test your changes locally before pushing.
4. Push your branch and open a Pull Request against `main`.
5. Ensure all CI checks (linting, tests, security, docker build) pass.
6. Await code review and address any feedback.

## Code Review Expectations
- Reviewers will check for logic, adherence to architecture, and code style.
- The PR author is responsible for fixing any issues raised.
- Avoid leaving unaddressed comments before merging.

## Merge Strategy
- PRs must have passing CI checks and approvals from CODEOWNERS before merging.
- We prefer **Squash and Merge** to maintain a clean history on `main`, but standard merges are acceptable for larger, multi-commit feature branches if the history is clean.

## Docker Workflow
All components run in Docker. Before committing, ensure the stack builds and runs:
```bash
docker compose config
docker compose build
docker compose up
```

## Local Development Setup
1. Clone the repository.
2. Install [pre-commit](https://pre-commit.com/): `pip install pre-commit && pre-commit install`.
3. Set up environment variables by copying `.env.example` to `.env`.
4. Ensure Docker and Docker Compose are installed.

## Testing Before Pushing
Run linting, formatting, and tests locally:
- Linting: `ruff check .`
- Formatting: `ruff format .`
- Tests: `pytest`
- Type checking: `mypy .`

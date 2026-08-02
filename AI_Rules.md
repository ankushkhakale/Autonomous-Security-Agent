---

# Commit Rules

Work in small, logical increments.

Never implement multiple unrelated features in a single commit.

Every meaningful milestone should end with a commit.

Commit messages must be concise, descriptive, and follow conventional commit style where appropriate.

Examples:

- feat: bootstrap docker compose stack
- feat: implement MCP server skeleton
- feat: add investigation agent scaffold
- fix: resolve MCP health check
- refactor: simplify graph router
- docs: update deployment instructions

Never leave large amounts of uncommitted work.

The repository should always be in a recoverable state.

---

# Code Style Rules

Write code that looks like it was written by an experienced software engineer.

Avoid AI-like coding patterns.

Do not generate unnecessary comments.

Comments should only exist when they explain non-obvious business logic or important architectural decisions.

Avoid decorative comments such as:

// Initialize variable
// Main function
// Process data

Prefer expressive function names over explanatory comments.

Keep functions focused and reasonably small.

Prefer readability over clever abstractions.

Avoid repetitive code patterns that make the implementation look AI-generated.

Use consistent naming throughout the repository.

---

# Human-Quality Code

The codebase should feel cohesive and human-written.

Do not generate boilerplate simply to increase code volume.

Avoid overengineering.

Avoid unnecessary design patterns.

Do not create abstractions until there is a real need.

Prefer simple, maintainable implementations.

Every file should have a clear responsibility.

Every module should be easy to understand in isolation.

---

# Secrets & Security

Never commit secrets.

Never expose:

- API keys
- Tokens
- Passwords
- SSH keys
- Private certificates
- Credentials
- Cloud access keys
- Database passwords
- OAuth secrets

Never hardcode secrets anywhere in the repository.

Never print secrets in logs.

Never include secrets in examples.

Never push secrets to GitHub, even temporarily.

Use environment variables for all sensitive configuration.

Every required environment variable must be documented in `.env.example` using placeholder values only.

Ensure `.gitignore` excludes:

- .env
- .env.*
- *.pem
- *.key
- credentials.json
- service-account.json
- node_modules/
- __pycache__/
- .venv/
- dist/
- build/

Before every commit, verify that no sensitive files are being tracked.

If a secret is accidentally created, remove it before committing. Never assume it can be deleted later.

---

# GitHub Rules

Assume this repository will become public.

Every commit should be safe to publish.

Never commit temporary files, local machine configuration, IDE metadata (except agreed project settings), generated credentials, or experimental code that is not intended to remain in the repository.

The repository should remain clean, professional, and reproducible at every stage of development.

---

# AI Output Rules

Do not blindly generate code.

Before implementing, reason about how the requested task fits into the existing architecture.

Do not modify unrelated files.

Do not rewrite working code unless explicitly instructed.

When implementing a task, complete only that task and stop.

Do not anticipate future milestones or implement features that have not yet been requested.

Preserve architectural consistency across the entire codebase.

# Git Workflow Rules

Every completed task must end with version control.

Workflow:

1. Verify the Definition of Done.
2. Ensure existing functionality still works.
3. Stage only files related to the current task.
4. Create one logical git commit.
5. Use clear conventional commit messages.
6. Never combine unrelated work into one commit.
7. Never rewrite git history.s
8. Never force push.
9. Never push automatically.
10. Wait for user approval before pushing to GitHub.

The repository should always be left in a clean, recoverable state.
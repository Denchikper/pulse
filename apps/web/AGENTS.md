# Pulse web

- Follow the root AGENTS.md. Run web commands from this directory using the pnpm version pinned in package.json.
- Register routes in main.tsx and put operator screens in pages/. Use i18n/navigation.tsx for locale-aware links and update both messages/ru.json and messages/en.json for visible text.
- Keep business rules in FastAPI and use its OpenAPI contract for integrations.
- Run pnpm lint, pnpm typecheck, pnpm build, and pnpm test.

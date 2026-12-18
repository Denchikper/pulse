# Pulse web

- Follow the root AGENTS.md. Run web commands from this directory using the pnpm version pinned in package.json.
- Put localized routes under app/[locale] and shared operator screens in the console route group.
- Use the navigation helpers in i18n/navigation.ts to preserve locale prefixes. Update both messages/ru.json and messages/en.json for visible text.
- Keep business rules in FastAPI and use its OpenAPI contract for integrations.
- Run pnpm lint, pnpm typecheck, pnpm build, and the HTTP smoke tests described in README.md.

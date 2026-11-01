# Plan

1. Add a provider-injected application service and standard-library local HTTP adapter in src/api. Keep API dependencies separate from frozen SDK packages; sanitize the browser response and serialize answer calls.
2. Build a Next App Router TypeScript web client with same-origin server proxy. Design a quiet research workspace: dated question composer, evidence inspector and a temporal article explorer. Use system fonts, restrained teal/ink/ivory palette and native accessible controls; no externally hosted assets.
3. Add synthetic pytest/Vitest/browser contracts before final validation. Browser fixtures are explicitly synthetic and cannot be enabled through HTTP requests in the production API.
4. Verify a local real reviewed graph read, build/type checks and cross-layer smoke. Document startup commands, source coverage and failure semantics. Keep all provider credentials in existing ignored Python environment.

Implementation references: https://nextjs.org/docs/app/getting-started/installation (manual App Router installation and supported Node version). Python HTTP adapter is local development infrastructure, not a public production service.

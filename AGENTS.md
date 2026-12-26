# Java Hybrid

This is an independent fork of redhat-developer/vscode-java. Write all Markdown files, release descriptions, build messages, code comments and UI source strings in English. Keep Brazilian Portuguese text in the extension localization catalog only. Tests may verify localized output. Respond to the maintainer in their language.

Keep installation, runtime configuration and troubleshooting in the root README.md. The VSIX uses this same file. Keep the upstream README for attribution.

## Ownership and versioning

- Keep the upstream version intact. Compile both extension hosts from TypeScript. Preserve the modern integration in `src/plugin.ts`, the shared code in `src/hybrid/` and the legacy source patch in `hybrid/patches/`. Never rewrite minified JavaScript. Keep the verified official distributions for the language servers, webviews and runtime assets.
- Keep fork build and maintenance scripts in `hybrid/scripts/`, adapter patches in `hybrid/patches/` and tests in `hybrid/tests/`. Preserve the upstream `scripts/` directory. Read hybrid/AGENTS.md before working on the adapter, syncing or packaging. Use `main` as the default branch. The first release is hybrid-v1.59.0-r1. Keep published tags immutable unless the maintainer explicitly requests a replacement. Follow the upstream release note format in hybrid/AGENTS.md.
- Preserve redhat.java for compatibility with the Java Extension Pack. Identify the local fork visibly as Java Hybrid - <upstream version> - r<revision>. Use the upstream version verbatim in both manifests. Track the positive revision separately in hybrid/base.json and use hybrid-v<version>-r<revision> tags. Increment for a new reviewed build on the same base. Start at r1 for a new upstream release. Keep old artifacts available.
- Never commit downloaded JDKs, VSIX files, user settings, cache directories or local credentials. Do not publish under Red Hat's identity. Keep work local unless explicitly authorized.

## Compatibility and tests

- Organize test assets under `hybrid/tests/` by purpose. Keep example projects in `fixtures/legacy/` and `fixtures/modern/`, unit tests in `unit/`, VS Code and build checks in `integration/`, and repeated debugger checks in `stress/`. Use the commands in `hybrid/AGENTS.md`. Generate working copies in `lab/` and keep version-specific settings inside each project.

- Write release notes only in English in hybrid/CHANGELOG-JAVA7.md. Append the original Red Hat notes unchanged when packaging. Keep UI localization independent of the changelog. See hybrid/AGENTS.md for packaging and UI checks.

- Isolate legacy and modern state per window. Preserve the Java 7 compiler, test and debug adapters. Keep the server JVM distinct from the project runtime.
- When UI strings change, update every catalog in hybrid/i18n in the same change. Check English, Brazilian Portuguese, Spanish, Korean, Simplified Chinese and Traditional Chinese. Do not translate command IDs, API keys, version numbers or runtime names.
- Run `npm ci --ignore-scripts`, `python -m unittest discover -s hybrid/tests/unit`, `node hybrid/tests/unit/client.js` and `python hybrid/scripts/update.py` from the repository root. Verify manifest identity, name, revision and locale coverage. Use isolated VS Code profiles for integration checks. Test Java 7 with Maven, Gradle, JUnit 4 and a real breakpoint. For Java 8 and later, preserve the project versions supported by the selected Red Hat release. Test a modern project using the latest LTS supported by that release when available. Select the JVM for each language server according to its own requirements. Record the JDKs actually tested and any coverage gaps. Document actual results and limitations in hybrid/VALIDATION.md.
- Do not install in a personal profile, reset user changes, push commits or enable scheduled services without authorization.

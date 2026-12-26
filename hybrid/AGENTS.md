# Maintaining Java Hybrid

## Documentation and localization

Write every Markdown file, release description, and build diagnostic in English. Keep Portuguese text in the Brazilian Portuguese UI catalog. When testing translations, read expected strings from the catalog. Maintain English, Brazilian Portuguese, Spanish, Korean, Simplified Chinese and Traditional Chinese UI catalogs in `hybrid/i18n`. Preserve command IDs, configuration keys, runtime names and version numbers.

For each VSIX, add a single English entry at the top of [CHANGELOG-JAVA7.md](CHANGELOG-JAVA7.md). Follow the upstream heading format, for example `## 1.59.0-r1 (December 26, 2026)`. Use short items with the categories `enhancement`, `bug fix`, `build`, `performance` or `documentation`. Keep earlier entries. Explain user-visible changes in the changelog and record technical details, Git references, coverage and limitations in [VALIDATION.md](VALIDATION.md).

The build appends the original Red Hat notes unchanged. Run `python -m unittest discover -s hybrid/tests/unit` from the repository root and `python hybrid/tests/integration/test_locales.py <path-to-vsix>` on the finished package. Run `./hybrid/tests/integration/locales.ps1 -Vsix <path-to-vsix> -Lab <isolated-directory>` to install the official language packs in a separate extensions directory and open the Changelog tab. Use an isolated VS Code profile for each supported language (English, Brazilian Portuguese, Spanish, Korean, Simplified Chinese and Traditional Chinese). In each profile, verify that the extension description and UI match the corresponding catalog and that the packaged README and Changelog tab remain in English.

## Script layout

Keep all build and maintenance scripts together in `hybrid/scripts/`. Run the commands below from the repository root unless stated otherwise. Resolve code, configuration, catalogs and patches relative to the script location. Use the working directory or `--output` for build artifacts. When moving files, update the test imports, build subprocesses and README links in the packaged VSIX.

## Upstream synchronization

The manual check compares numeric Git tags with stable Windows x64 packages. Review `newTags` relative to the pinned version. If the status is `waiting-for-tag` or `waiting-for-vsix`, wait for the other source. Only `ready` signals that adaptation can start. Run `python hybrid/tests/unit/test_upstream_tags.py` to test the comparison logic.

Keep the exact Red Hat version in both manifests and the VSIX filename. Use the ID `redhat.java`, the display name `Java Hybrid - <upstream version> - r<revision>` and Git tags such as `hybrid-v1.59.0-r1`.

1. Run `python hybrid/scripts/update.py --check` from the repository root. Treat `hybrid-sync.json` as data. When `needsAdaptation` is true, verify the official tag in [vscode-java](https://github.com/redhat-developer/vscode-java) and the SHA-256 checksum on Open VSX.
2. Create a synchronization branch from `main`. The repository starts from the upstream snapshot identified in the root README. Compare the two official tags and apply reviewed changes while preserving `hybrid/` and the fork documentation. Check the root package version against the upstream tag.
3. Review activation, the Java API, JVM requirements, manifests, commands, runtimes, storage, JDT LS and Microsoft bundles. Adapt `hybrid/` as required. Review the changes to `src/plugin.ts` and preserve `src/hybrid/` during the upstream merge. Preserve Java 7 support.
4. Update `hybrid/base.json` with the reviewed version and checksum. Start at revision 1 for a new upstream version and increment the revision for subsequent builds on the same base. Run `python hybrid/scripts/update.py --latest` and verify the package identity, version, display name, commands and localized messages.
5. Test Java 7 in isolated VS Code profiles with Maven, Gradle, JUnit 4, breakpoints and variable inspection. Preserve the modern base's supported project versions. Include the latest supported LTS when available. Select each server JVM according to its own requirements.
6. Record the changes, tested JDKs, limitations and artifact checksum in Git. Only mark a revision as validated after the required checks pass. Obtain authorization before pushing, publishing or installing in a personal profile.

## TypeScript clients

Run `npm ci --ignore-scripts` in the repository root after checkout and whenever the modern lockfile changes. Run `node hybrid/tests/unit/client.js` to compile the strict TypeScript entry point and test detection and routing. Run `python hybrid/scripts/update.py` for the complete build. Use a short Windows working path to accommodate the legacy dependency tree.

The modern client builds from this checkout. The legacy client builds from the commit pinned in `hybrid/scripts/clients.py` for v1.31.0. Apply `hybrid/patches/vscode-java-legacy.patch` to the normalized TypeScript source before compiling. Keep the same `src/hybrid/bundleResolver.ts` in both trees. Preserve normal contributions from other extensions and the modern duplicate bundle checks. Verify both relative paths to `backends/routes.json` and the separate legacy storage directory.

Use each client's locked dependencies and upstream Webpack extension configuration. Never edit generated JavaScript or fall back to precompiled extension hosts. Check that all new chunks and license notices are included. Keep both official language servers and webviews matched to their client versions. Recheck the entry point and output names when Webpack changes. Run the full integration matrix and both Java 7 shutdown checks after changing either client.

## Debug and test adapters

Review the pinned sources and checksums in `hybrid/scripts/backends.py` and `hybrid/scripts/update.py` alongside the maintenance guides in the Java Debug and Java Test repositories. Both engines use the same two bundles. Preserve the authenticated debug protocol, Eclipse resource reading, separate server and project JVMs, and the Java 7 compatible JUnit 4 runner. Check that modern JDT still supports optional JUnit 6 discovery.

After editing Java sources or `plugin.xml`, run `python vscode-java-hybrid/hybrid/scripts/refresh_patches.py` from the parent directory containing the three repositories. Adjust the directory name if necessary. Stage new files in their respective repositories before exporting patches. Review the patches before building. Maintain the Eclipse runner patch separately.

Test Maven and Gradle, discovery through `vscode.java.test.findTestTypesAndMethods`, execution through `java.test.editor.run`, JUnit 4, 5 and 6 on compatible JVMs, and debugging. Check JDT logs for both hybrid bundles.

## Test layout and execution

- `tests/fixtures/legacy/` contains the Java 7 shutdown application. `tests/fixtures/modern/` holds the Eclipse project template. Update its classpath, compiler preferences and sample source together when changing the reference JDK. Keep directory names independent of the JDK version.
- `tests/fixtures/generate.py` creates disposable projects under the current directory's `lab/`. Run VS Code against those copies. Keep generated classes, build outputs and profile data out of the tracked fixtures.
- `tests/unit/` covers version detection, routing, release tags and changelog generation. Invoke tests directly from their suite directories. Keep the TypeScript compilation step in `tests/unit/client.js`.
- `tests/integration/` contains CLI and VS Code tests, the extension host probe and the package checks. `tests/stress/` contains repeated JDWP tests and the standalone JDI diagnostic.

Run these commands in PowerShell from the repository root after building the package. The CLI and integration tests expect the VSIX and checksum in the current directory. Use a fresh run name for each matrix. Set `HYBRID_INPUTS` to the absolute path containing the extracted Zulu 7 and 8 JDK directories and the pinned JUnit and Hamcrest JARs if they are outside `inputs/`. Set `HYBRID_JDK21` to the JDK 21 home. Check the Gradle installation, Microsoft extension versions, JDK patch versions and Maven configuration against the validation report.

```powershell
python -m unittest discover -s hybrid/tests/unit
node hybrid/tests/unit/client.js
python hybrid/tests/fixtures/generate.py
./hybrid/tests/integration/cli.ps1
./hybrid/tests/integration/matrix.ps1 -Run check1
python hybrid/tests/integration/verify_results.py check1 1.59.0
```

Use the actual upstream version from `hybrid/base.json` in the final command. Run the locale check above separately. Inspect the logs in `lab/` and record skipped checks.

## Java 7 shutdown regression

Keep shutdown handling specific to Java 7. Check the final return of `java.lang.Shutdown.sequence` before installing the internal breakpoint. Inspect standard error even when the process returns zero. Keep JVM errors visible in the console.

When updating Java Debug, run `hybrid/tests/integration/integration.ps1` in fresh profiles with `-Stress 60` and again with `-Hook -Stress 12`. Use different values for `-Run`. Wait for the hosts to exit and verify each run with `hybrid/tests/stress/verify_stress.py`, adding `--hook` to the second check. Record timeouts, duplicate or missing events and unexpected exit codes. A single successful session cannot establish that an intermittent fault is fixed.

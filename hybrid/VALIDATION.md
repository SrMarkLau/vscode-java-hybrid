# Java Hybrid 1.59.0-r1 validation

The SHA-256 checksum for `java-hybrid-1.59.0-r1-win32-x64.vsix` is `4f1efa6bad92b666b21f42adfd2bb81586b80ec0ce1a13c42c9d0aa165f18e94`. Archive metadata can cause a later build to have a different checksum.

Both extension hosts were compiled from TypeScript and tested on December 29, 2026. The modern host uses the fork of Red Hat Java 1.59.0. The legacy host uses commit `2750483ee9f9bb7768bce8388d1eb27341317ec1` from Red Hat Java 1.31.0 with the legacy source patch. Both hosts use the same bundle resolver. The original distributions supply the language servers and webviews. Webpack reported a dynamic require warning in the legacy vscode-languageserver-types dependency.

The build invokes Python unit test discovery and the TypeScript client tests directly. The seven Python tests and the detector and bundle routing checks passed. A recursive comparison of all 817 archive entries with the previous r1 package, including nested JAR and ZIP contents, found changes only to the build commands and links in the packaged README. The update check ran from `hybrid/scripts/update.py`. A separate run of `hybrid/scripts/refresh_patches.py` reproduced both Microsoft adapter patches byte for byte. The integration and shutdown checks use the package identified above.

## Coverage

The tests installed the VSIX in isolated VS Code profiles with Debugger for Java 0.60.1 and Test Runner for Java 0.47.0. The integration matrix checks that both Java bundles start in the legacy and modern language servers.

| Project | Project JVM | Checks |
| --- | --- | --- |
| Maven and Gradle 4.10.3 | Zulu 7u352 | JUnit 4, debugging and execution |
| Maven | Zulu 8u422 | JUnit 4 and 5, debugging and execution |
| Maven | JDK 21.0.12.1 | JUnit 4 and 6, debugging and execution |
| Eclipse | Java 21 | Compilation, symbols and diagnostics |

The debugger stopped at line 6 in the Maven and Gradle applications, evaluated `answer` as 42 and resumed execution. Test Runner discovered two methods per project and ran tests on the expected JVM. The verifier also checked the local build logs.

The Java 7 shutdown tests passed 60 normal sessions and 12 explicit exits with a shutdown hook for each of Maven and Gradle (144 sessions in all). Each session stopped at the breakpoint and evaluated `answer` as 42. Normal exits returned 0. Explicit exits returned 17 and printed the hook marker. No duplicate exit events, JDWP errors or timeouts were observed.

The release notes include one entry for the fork followed by the original Red Hat history. The extension displays the repository README with links to the tagged sources. All six UI catalogs passed verification. Separate VS Code profiles opened the Changelog tab and checked the installed description, command title, README and changelog in English, Brazilian Portuguese, Spanish, Korean, Simplified Chinese and Traditional Chinese. Runtime messages were also exercised in English and Brazilian Portuguese.

## Limitations

The fork keeps the `redhat.java` identifier. In one Brazilian Portuguese profile with default Marketplace settings the extension tab showed the upstream title despite the installed manifest identifying Java Hybrid. The six isolated localization checks disabled automatic update checks and updates in those profiles to verify the local package.

These checks use sample projects. Static Java version detection may require manual selection when build profiles or external parent projects determine the target version. The JDWP shutdown workaround relies on the implementation of `java.lang.Shutdown.sequence` in HotSpot 7. The debugger follows its normal path if the expected method structure is unavailable. The shutdown sample cannot rule out intermittent failures. Other Java 7 distributions, remote debugging and forced termination were outside its scope.

The suite under `hybrid/tests/` uses generated projects and isolated VS Code profiles in `lab/`. The modern Eclipse fixture currently targets Java 21. The verifier reads the expected bytecode level from its Eclipse compiler preferences. Integration scripts reference local JDK, Maven, Gradle, library and VS Code paths. Review these paths and test fixtures before running the scripts. See the [root README](../README.md) for changelog and version detection tests.

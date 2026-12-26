# Java Hybrid

An independent Windows x64 fork of [Language Support for Java by Red Hat](https://github.com/redhat-developer/vscode-java). Java Hybrid selects a language server for the project and shares its debug and test adapters across both engines.

**1.59.0-r1** · [Release notes](hybrid/CHANGELOG-JAVA7.md) · [Validation report](hybrid/VALIDATION.md)

| Project | Language support base | Runtime |
| --- | --- | --- |
| Java 7 | 1.31.0 | Configure a project JDK 7 and a separate JDK 21 for the language server |
| Java 8 and later | 1.59.0 | Use a supported project JDK and the bundled server runtime |

## Install

1. Download the [Windows x64 VSIX](https://github.com/SrMarkLau/vscode-java-hybrid/releases/download/hybrid-v1.59.0-r1/java-hybrid-1.59.0-r1-win32-x64.vsix) or build it from source.
2. Use a separate profile to try the fork. It shares the `redhat.java` identifier with the official extension and replaces it in that profile.
3. In VS Code 1.106 or later, run **Extensions: Install from VSIX...** and select the Windows x64 package. If another build has the same version number, uninstall it from the selected profile and restart VS Code first.
4. Check that the display name includes **Java Hybrid**, the Red Hat base version and the expected revision. Disable automatic updates for this extension to retain the fork. Leave `JDT_LS_PATH` unset.
5. Keep the Microsoft Java extensions enabled. The tested clients are Debugger for Java 0.60.1 and Test Runner for Java 0.47.0. Older debugger clients may lack support for the authenticated protocol.

To switch back, install the official version of `redhat.java` in that profile.

## Select the language engine

Run **Java Hybrid: Select Engine** or click the status bar item. The `javaHybrid.mode` setting accepts `auto`, `legacy` and `modern`. Reload the window after changing the project Java version. Each window runs one engine. Java 7 takes precedence in mixed workspaces, so open projects that require different engines in separate windows.

Automatic detection reads Maven, Gradle and Eclipse configuration files. It checks up to 150 files per folder and up to 1 MiB per file. It recognizes simple Gradle properties and checks `.java-version`, `.sdkmanrc` and `.tool-versions` when the build omits the Java version. Profiles and inherited settings may require manual selection.

## Configure Java 7

Use the legacy engine only for trusted projects. Add the actual JDK 7 path to `java.configuration.runtimes` and keep existing entries. This example assumes a JDK installed in `C:/Java/jdk7`.

```json
{
  "java.configuration.runtimes": [
    { "name": "JavaSE-1.7", "path": "C:/Java/jdk7" }
  ]
}
```

The legacy language server requires JDK 21. If you configure `java.jdt.ls.java.home`, point it to the server JDK. The modern engine uses its bundled runtime.

For Gradle 4.10.3, set `java.import.gradle.java.home` to a JDK 8 installation, disable `java.gradle.buildServer.enabled` and configure the build to use the Java 7 compiler and runtime when required.

## Debug and test

Both engines use the same Java Hybrid debug and test bundles, versions 0.53.2 and 0.43.1 respectively. The fork adds a compatible Eclipse test runner to the classpath for JUnit 4 on Java 7. JUnit 6 requires the modern engine.

To debug a JUnit 4 test directly, open the test file and run **Java Hybrid: Debug JUnit 4 Tests**. The class name must match the file name and JUnit 4 must be on the classpath. The command uses `JUnitCore` on the project JVM.

The interface supports English, Brazilian Portuguese, Spanish, Korean, Simplified Chinese and Traditional Chinese. Release notes are in English.

## Build on Windows x64

Use Git, Python 3.12, Node.js 22+, curl.exe and a JDK 21 installation. Set `HYBRID_JDK21` or `JAVA_HOME` to that JDK. From the repository root, run

```powershell
npm ci --ignore-scripts
python -m unittest discover -s hybrid/tests/unit
node hybrid/tests/unit/client.js
python hybrid/scripts/update.py
```

The build compiles both extension clients from TypeScript using their respective npm lockfiles and Webpack configurations. The modern client uses this checkout. The legacy client uses [Red Hat Java 1.31.0](https://github.com/redhat-developer/vscode-java/tree/2750483ee9f9bb7768bce8388d1eb27341317ec1) with a source patch and the shared bundle resolver. Official packages supply the language servers, webviews and runtime assets.

The build downloads pinned dependencies, including the Java 7 compiler, into the ignored `inputs` directory. It applies the [adapter patches](hybrid/patches) to the pinned sources and creates the VSIX and SHA-256 file in the working directory. The project JDKs remain separate installations.

The VSIX includes the modified adapter sources, pinned commits and license notices in `backends/`.

Run `python hybrid/scripts/update.py --check` locally to compare Red Hat release tags with the latest stable Windows x64 package on Open VSX. Review the [maintenance instructions](hybrid/AGENTS.md) before adopting a new base.

## Source and attribution

The source snapshot is based on [redhat-developer/vscode-java v1.59.0](https://github.com/redhat-developer/vscode-java/tree/b637ecb6f5373b04a5e891ac344d00865cc64cd2). The hybrid entry point, Java detector, test command and bundle resolver live in `src/hybrid/`. See the [build scripts](hybrid/scripts) and [compatibility patches](hybrid/patches). [Backend sources and pinned commits](hybrid/scripts/backends.py) include Microsoft Java Debug, Microsoft Java Test and the Eclipse JUnit runner. See the [license](LICENSE), [upstream README](README.redhat.md) and notices included with the package. This project is unaffiliated with Red Hat and Microsoft.

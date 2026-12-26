# Change Log

## 1.59.0-r1 (December 26, 2026)
 * build - Compile both extension clients from TypeScript and resolve the shared debug and test bundles before the language server starts.
 * enhancement - Select the legacy language server for Java 7 projects and the modern server for supported Java 8 and later projects. Keep their workspace caches separate.
 * enhancement - Detect Java versions in Maven, Gradle and Eclipse projects and allow manual engine selection.
 * enhancement - Use shared Java debug and test bundles across both language servers.
 * enhancement - Run and debug JUnit 4 tests on Java 7 with a compatible Eclipse runner.
 * bug fix - Read source files on older Eclipse versions while preserving file encoding and byte order marks.
 * bug fix - Disconnect JDWP after shutdown hooks on compatible Java 7 VMs and report the actual process exit code in the internal console.
 * bug fix - Resolve the project JVM for Java 8 compact profiles and handle optional JUnit 6 APIs on older JDT versions.
 * enhancement - Localize the extension controls in English, Brazilian Portuguese, Spanish, Korean, Simplified Chinese and Traditional Chinese.
 * build - Preserve the Red Hat extension version and track the Java Hybrid revision separately.

# Experimental Java instrumentation build for Orbis

Status: isolated feature branch on the validation fork `dzieminskidaniel6-sys/orbis-openjdk-jvmti`; not merged upstream, not published, and not tested on a PS4.

The downstream objective is a newer Cyrene Launcher version where Ely.by online play actually works. This experiment only supplies a candidate runtime; it is not proof of online play.

## Motivation

Cyrene's Ely.by integration uses Authlib Injector as documented by Ely.by. Authlib Injector is a Java agent. The existing Orbis JDK 17/21/25 builds explicitly disabled JVM TI (`-jvmti`) and their runtime images did not include `java.instrument`; changing only the module manifest is not a solution.

## Experimental build changes

- Enable the OpenJDK `jvmti` feature in all three version-specific `build.py` configure profiles (and the JDK 25 manual configure helper).
- Add `java.instrument` to each exported `RUNTIME_MODULES` image.
- Include the corresponding `libinstrument` native module (`instrument`) in the reviewed Orbis server native module profile so it is audited, linked, exported, and checked with the rest of the runtime. Upstream `libinstrument` also uses `JLI_ManifestIterate`, so the Orbis link table embeds only the reviewed `parse_manifest.o`, `jli_util.o` and zlib objects needed for that API. The platform launcher object is deliberately excluded because its re-exec, access and guard-page paths have no Orbis route. The optional weak HotSpot `collector_func_load` hook is explicitly classified as deferred-unreachable with source evidence in `forte.cpp`; it resolves to zero and is null-guarded when JVM TI is enabled.
- Update all affected `versions.lock.json` SHA-256 records.
- Add a static test that asserts the configure profiles, module images, and native module profile stay aligned, and that every locked export input still matches its SHA-256 record. Existing runtime-image and native-package checks then validate the generated outputs during a hosted build.

## Safety boundary

This experiment does not yet establish:

1. that the Orbis HotSpot port can compile and link with JVM TI enabled;
2. that `libinstrument` has only supported Orbis imports or initializes correctly;
3. that `java.instrument` is present and loadable in the generated image;
4. that an Authlib Injector premain agent starts successfully under JNI on PS4; or
5. that Ely.by session authentication and Minecraft launch work on the owner's CUH-1216B.

Do not publish to the rolling `download` release from this branch. The validation fork's workflow is dispatched with `publish=false`; its fork default branch only received a harmless workflow-registration comment so GitHub Actions would list the workflow. Any artifacts are experimental and only establish host build/module evidence. The upstream and default launcher runtime releases remain unchanged.

Hosted validation history:

- `50479493949` was cancelled before use because it predated the native link-order fix.
- `50480448870` compiled JVM TI, `java.instrument` and `libinstrument.so`, but failed the native audit with four unclassified symbols per runtime: `_execve`, `access`, `pthread_attr_setguardsize` from the unnecessary platform launcher object, and the weak optional `collector_func_load` hook. No capability claim was made from this failed build.
- Current retry: https://github.com/dzieminskidaniel6-sys/orbis-openjdk-jvmti/actions/runs/50482382697 (`publish=false`, source `ddc6747`).

## Planned validation

- Run host `tests/` and lock-file checks.
- Build the Orbis Java 17/21/25 matrix on GitHub Actions with the pinned SDKs/boot JDKs.
- Inspect module and native import audits and each generated `release`/module inventory for `java.instrument` and `instrument`.
- If successful, add a small Orbis JVM smoke probe using a test Java agent whose `premain` records a non-secret marker, then run that PKG on the target PS4 before proposing any launcher runtime update.

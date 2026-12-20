# Core 0.5.17 — Fabric 26.3 shutdown compatibility

Quitting a modded integrated world can call IntegratedServer.halt after the
server thread has already terminated. Minecraft 26.3 first calls executeBlocking
to dispatch player cleanup, then calls the superclass halt and LAN cleanup.
Dispatching to a terminated event loop leaves the client waiting indefinitely.
Thread dumps reproduced the same wait with and without individual optimizers.

IntegratedServerShutdownMixin redirects only that dispatch. A live server keeps
the original executeBlocking behavior. A terminated server receives no new queued
task; the remaining superclass halt and LAN-pinger cleanup still execute. The
guard never stops a live server early and does not modify world saving.

Core is versioned as 0.5.17 to preserve the published 0.5.16 JARs. The GitHub
0.5.16 Wave API, player and history sources are unchanged. Lyrics 0.1.5 and
universal Together 0.2.2 remain compatible; Visualizer is excluded.

Target: Minecraft 26.3, Java 25. The user-profile compatibility harness uses
Loader 0.20.1 and Fabric API 0.170.0+26.3, with the API JAR checked against its
official Maven checksum. Source builds use the existing pinned Fabric toolchain.

## Validation

Build, 25 Core logic checks and 16 Together room checks passed. The 0.5.17
production candidate is currently being tested against the complete isolated
modpack. Fresh online verification and successful process exit are required
before release; a gameplay PASS file alone does not satisfy this requirement.

The earlier 0.5.16 build passed all gameplay assertions on the updated Fabric
dependencies, but complete-pack runs reproduced the shutdown wait. An animation
conflict notice and first-run tutorial from Punchy Moves also blocked unattended
HUD checks. The user removed Not Enough Animations. The test harness dismisses
only those informational screens in its own isolated copy and disables background
FPS throttling there to allow frame capture. Actual player configs are untouched.

## Reproduce

Use JDK 25 and run `gradlew.bat build`, then `python tools/verify_port.py`.
The compatibility harness requires the retained baseline 26.3 production fixture
and the Modrinth King Pack profile. It copies JARs into build/, with no player
worlds, tokens or account files. Run
`python tools/check_fabric263_profile.py --pack --candidate` for local signed
candidates and add `--online-candidate` after the verified manifest is published.
The harness requires a PASS report, completed Together checks and process exit 0.

Live Yandex login and simultaneous audio playback by two real accounts remain
untested. Local WAV/MP3 and synthetic room state are used for game validation.

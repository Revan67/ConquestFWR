# Prominent notice of modifications

**ConquestFWR is a modified version of the Conquest: Frontier Wars Program.** The entire
Program Derivative, as a whole, and every recipient are subject to the exact terms of the
[Public License for Conquest: Frontier Wars Program and Source Code](Conquest%20Source%20License.txt),
copyright © December 2013, Fever Pitch Studios. This record grants no additional rights
and makes no changes to that license.

## Changes to the distributed work

The dates below identify the work and its author. A single publication can contain
changes made on several dates. The entries describe implementation changes. The
[playtest checklist](README.md#test-the-first-mission) identifies remaining runtime issues.

| Date | Author | Changes |
| --- | --- | --- |
| 2022-12-25 | Revan67 | Imported the development source and began converting projects to Visual Studio 2022. |
| 2026-03-25 through 2026-05-26 | Revan67 | Updated Windows and DirectX build support, added compatibility headers and reproducible data generation, and made initial runtime corrections. |
| 2026-08-20 through 2026-08-30 | Revan67 | Revised retail data layouts and campaign interfaces. Updated rendering, movement, combat, explosions, construction and missions. Added engine rebuilds, campaign projects, build and deployment scripts, tests and documentation. |
| 2026-08-30 | Revan67 | Added the distribution checklist, provenance warnings and automatic copying of required notices during deployment. |
| 2026-09-04 | Revan67 | Corrected toolbar resource alignment at scaled resolutions. |
| 2026-09-27 | Revan67 | Separated build configurations and outputs, added manifest and deployment checks, revised project guidance and excluded the manual and three Bink runtime DLLs from the current source tree. |
| 2026-09-27 | Revan67 / ConquestFWR | Corrected projectile direction, harvester attachments and packets, toolbar actions, texture state, sector visibility, construction effects, ship glows and markers, and Direct3D 9 depth attachment. Removed temporary renderer measurements. |
| 2026-10-12 | Revan67 / ConquestFWR | Updated DocuView mission and save conversion with layout checks, revised ownership of HQ placement previews and removed temporary toolbar and texture logging. |
| 2026-10-16 | Revan67 / ConquestFWR | Corrected the English trademark resource and made build and deployment fingerprint ordering consistent. |
| 2026-10-24 | Revan67 / ConquestFWR | Added exact-size checks and retail docking ability translation for three menu consumers of the SpecialAbilities table. |
| 2026-12-07 | Revan67 / ConquestFWR | Documented save and reload failures and remaining gameplay checks. |
| 2026-12-29 | Revan67 / ConquestFWR | Updated campaign scripting, database records, fog of war, ships, weapons, harvesting, construction, interface and network behavior, rendering and compatibility code. Propagated Debug deployment settings to engine builds. |
| 2026-12-30 | Revan67 | Excluded local diagnostics, build symbols and stale DACOM import libraries and export files from the source tree. Revised build, configuration, deployment, testing and distribution guidance. |

Keep this notice with source and compiled copies. Add a dated entry with the author and
scope of each further material modification before distribution. See [LEGAL.md](LEGAL.md)
for the accompanying notices and distribution checklist.

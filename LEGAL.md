# License notices and distribution policy

**Modified Program Derivative.** ConquestFWR incorporates modifications by Revan67,
listed by date in [MODIFICATIONS.md](MODIFICATIONS.md). The entire work and every
recipient are subject to the exact terms of the
[Public License for Conquest: Frontier Wars Program and Source Code](Conquest%20Source%20License.txt),
copyright © December 2013, Fever Pitch Studios. Preserve the original copyright,
absence-of-warranty and limitation-of-liability notices.

This document describes project procedures. It grants no rights, offers no legal advice
and makes no amendment or addition to the source license. The license controls.

**Open issue with the supplied text.** Section 6 ends mid-sentence in the development
source package and in a separate source mirror. The repository preserves the supplied
text verbatim. Do not supply a guessed ending or describe the copy as complete. The
effect of this omission on distribution remains unresolved. Seek clarification from
the rights holder before relying on the missing language.

## What must accompany each copy

When conveying source, a modified tree or a compiled build, keep these files together
and make the notices conspicuous.

| File | Purpose |
| --- | --- |
| [Conquest Source License.txt](Conquest%20Source%20License.txt) | Original license text, including the copyright, warranty and liability provisions |
| [MODIFICATIONS.md](MODIFICATIONS.md) | Prominent statement that the work is modified, with the relevant dates and authors |
| [LEGAL.md](LEGAL.md) | Project distribution checklist and unresolved third-party questions |

Both [Build-Conquest.ps1](Build-Conquest.ps1) when deploying and
[Deploy-Conquest.ps1](Deploy-Conquest.ps1) copy these files. If you package outputs
directly, include the notices yourself. A build manifest identifies local artifacts.
It cannot establish permission to distribute their contents.

- Keep the work non-commercial. Do not ask for or accept payment, donations, expenses,
  gratuities, usage fees or other consideration in exchange for the Program, a derivative,
  distribution, warranty or support.
- State prominently that the entire Program Derivative and all recipients are subject to
  the exact same license terms. Keep the license intact. Do not impose conflicting terms.
- Preserve each contributor's public attribution and date in the modification record.
  Git history alone is insufficient for a separately distributed copy.
- Check third-party rights separately. If the applicable obligations cannot all be met,
  do not use, modify or convey the affected material.

## Game content and third-party components

Use a lawfully obtained installation as the source of the runtime files for your own
test copies. Do not package an installed game directory as a project build. It can
contain retail executables, archives, missions, media, third-party runtimes, local
settings and personal saves.

The original development tree contains historical tools, libraries and binaries.
Their presence in that tree alone cannot establish a redistribution grant from
another rights holder.

| Component | Provenance and handling |
| --- | --- |
| Bink runtime | Two copies of `binkw32.dll` under `Code/Libs/ImplicitDLL` came with the initial source import. A later root copy matched an installed retail game. All carry RAD Game Tools notices. No accompanying redistribution grant was identified. All three are excluded from the current tree. |
| Bink build inputs | Headers under `Code/Libs/Include/bink` and the `binkw32.lib` import libraries came with the original import. The VideoSystem build uses them. They do not supply the runtime DLL. Separate redistribution rights remain unconfirmed. |
| Game field manual | `Conquest_Frontier_Wars_Manual.pdf` was added in May 2026 and differs from the installed edition. Its notice names Digital Anvil and Microsoft and requires Microsoft's express written permission to reproduce it. This edition remains excluded pending documented permission. |
| SDKs and other dependencies | Use locally installed development packages. Record the origin and applicable rights for each added component before including any part of it in a distribution. |

Removing a file from the current tree leaves older Git history and prior distributions
intact. Review the actual files and history you intend to share.

## Compatibility work

Limit comparisons to what is needed for the rebuilt game to interoperate with a
lawfully obtained copy. Useful functional facts include module export names, calling
conventions, field offsets, record sizes and observable input and output behavior.
Write the implementation and tests independently.

Keep separately obtained retail binaries and patches, extracted assets, copied
implementation text, disassembly, decompiler output, private reports, traces, dumps,
keys and credentials out of the public repository. The project does not authorize
circumventing copy protection or distributing tools for that purpose.

For background, see [17 U.S.C. § 1201(f)](https://uscode.house.gov/view.xhtml?edition=prelim&num=0&req=granuleid%3AUSC-prelim-title17-section1201)
and the U.S. Copyright Office's [section 1201 study](https://www.copyright.gov/policy/1201/)
and [2024 rulemaking](https://www.copyright.gov/1201/2024/). The applicability of an
exception depends on the circumstances and jurisdiction. If the legal basis is
uncertain, stop and obtain specific permission or qualified advice.

## Before publishing or packaging

1. Confirm the author can provide the change under the governing terms. Check that
   the date, authorship and description match the files being distributed.
2. Inspect the actual file list, changes and outgoing commits. Exclude private
   records, account paths, generated output and unrelated binaries.
3. Identify the source and redistribution basis for every added dependency and
   packaged binary. Withhold any affected material until unresolved rights are settled.
4. Check the notices in the finished copy, including the unaltered supplied license.
   Keep all distribution non-commercial and free of conflicting obligations.

The open license-text and third-party questions above remain relevant to any further
distribution. Passing this checklist or building successfully cannot resolve them.

# Conquest: Frontier Wars Restoration

ConquestFWR is a community effort to bring the 2001 Windows game back to a buildable,
playable state. The released development source came from the unfinished sequel,
*Conquest: Vyrium Uprising* (CQ2). The original game's behavior, campaign interfaces
and data formats guide the restoration. The current client uses Direct3D 9 on Win32.

**Status — stabilization.** Both Debug and Final are test builds. Final is the name of
the optimized configuration. Campaign 1, rendering and save compatibility still need
testing. Bring your own retail installation and use disposable test copies.

> **Modified Program Derivative.** Revan67's [dated changes](MODIFICATIONS.md) are
> distributed non-commercially. The entire work and every recipient are subject to
> the exact terms of the [Fever Pitch Studios source license](Conquest%20Source%20License.txt)
> (December 2013), including its warranty and liability provisions. Read the
> [distribution policy and unresolved provenance questions](LEGAL.md) before sharing a copy.

[Build](#build-from-source) · [Configure](#prepare-two-test-copies) · [Deploy](#deploy-and-run) ·
[Test](#test-the-first-mission) · [Contribute](#contributing)

## Build from source

Use Windows 10 or 11 with 32-bit application support. Start from a Git clone. The build
and deployment scripts use the current Git revision and a fingerprint of the checkout.
A downloaded source ZIP lacks that revision information.

| Requirement | What to install or check |
| --- | --- |
| Visual Studio 2022 | Desktop development with C++, v143 x86 tools and a Windows SDK. The script checks the standard Enterprise, Professional, Community and Build Tools paths. |
| Git for Windows | Make `git` available in PowerShell. |
| Python 3 | Install the Windows `py` launcher. The Globals project uses [xmiff2](Tools/xmiff2/xmiff2.py) to compile game data. |
| DirectX SDK, June 2010 | Put `DXSDK` beside the checkout. [Directory.Build.props](Directory.Build.props) uses `..\DXSDK\Include` and `..\DXSDK\Lib\x86`. |

For example, if the checkout is `D:\src\ConquestFWR`, the header should be at
`D:\src\DXSDK\Include\d3dx9.h`. Check for `d3dx9.lib`, `d3dx9d.lib` and `DxGuid.lib` in
the x86 library directory. If the SDK installer reports `S1023`, you can extract just the
headers and libraries from your SDK package with 7-Zip. From the checkout root, run
`7z x C:\Downloads\DXSDK_Jun10.exe -o".." "DXSDK/Include/*" "DXSDK/Lib/*"`.
The runtime dependencies below must be installed separately.

**Keep `-NoDeploy` on both build commands.** Without it the build also replaces files in
the configured game directory. Run the wrappers one at a time in PowerShell from the
checkout root. Stop on the first error.

```powershell
.\build-debug.cmd -NoDeploy
if ($LASTEXITCODE) { throw 'Debug build failed' }

.\build-final.cmd -NoDeploy
if ($LASTEXITCODE) { throw 'Final build failed' }
```

[Build-Conquest.ps1](Build-Conquest.ps1) rebuilds the foundation libraries and engine,
the application and its DLLs, and 18 campaign modules (`SCRIPT01`–`SCRIPT16`, `Mantis_T`,
`Sol_T`). Debug uses Debug dependencies. Final uses Release engine and campaign projects.
Check `Build-Manifests\Debug-latest.json` and `Build-Manifests\Final-latest.json` for the
revision and artifact hashes. Building just `Conquest.sln` skips parts of this sequence.

## Prepare two test copies

1. Copy a lawfully obtained, working retail installation to two **separate** directories
   outside the checkout. Keep the original game and saves untouched. Use a fresh test
   profile and separate test saves for each configuration. Keep the game archives,
   missions, music, movies, configuration and the installation's own `binkw32.dll`.
2. Check the x86 Visual C++ runtime and DirectX 9 components. Both builds need
   `d3dx9_43.dll`. Debug also needs the SDK's **debug** runtime, `d3dx9d_43.dll`.
   Final engine modules use `VCRUNTIME140.dll`. Use the appropriate runtime installers.
3. Edit the **copy's** `Conquest.ini` in each directory. Start from the installed retail
   file. The development INI under `Code\App\Src` has different DLL paths and renderer
   settings. Deployment preserves the destination INI.

In `[Libraries]`, insert `DLL\TextureManager.dll` immediately after `DLL\TextureLibrary.dll`.
After `DLL\VertexBufferManager.dll`, add the following entries in order. Keep existing
entries and avoid duplicates.

```ini
DLL\StringTable.dll
DLL\MaterialManager.dll
DLL\VideoSystem.dll
DLL\ParticleEffect.dll
DLL\MeshManager.dll
```

In `[System]`, keep `IRenderPipeline = Rend0`. After `VertexBufferManager` add these
interfaces in order.

```ini
IStringTable
IVideoSystem
IMaterialManager
IParticleManager
IMeshManager
ITManager
```

The tested `[Video]` settings use `GDI = on` for Debug and `GDI = off` for Final.

## Deploy and run

Close the game. Set these example paths to the two copies you prepared. Check the
destinations before running the commands. Deployment replaces binaries in the game
root, `DLL` and `Scripts` and copies the notices, launchers and build manifest.

```powershell
$debugDir = 'D:\CFW-Test\Debug'
$finalDir = 'D:\CFW-Test\Final'

.\deploy-debug.cmd -DeployDirectory $debugDir
if ($LASTEXITCODE) { throw 'Debug deployment failed' }

.\deploy-final.cmd -DeployDirectory $finalDir
if ($LASTEXITCODE) { throw 'Final deployment failed' }
```

[Deploy-Conquest.ps1](Deploy-Conquest.ps1) checks the revision, build inputs and
artifact hashes before copying, then verifies the copies. Check `build-manifest.json`
in each destination. Changes to documentation and other non-ignored files can invalidate
the fingerprint. Rebuild the affected configuration if the inputs have changed.

For a custom directory, start the game with that directory as its working directory.
Use `$finalDir` for the second test after closing Debug. Run one client at a time.

```powershell
$gameDir = $debugDir
Start-Process -FilePath (Join-Path $gameDir 'Conquest.exe') -WorkingDirectory $gameDir
```

The supplied launchers always use the fixed paths below, even when copied to a custom
directory. These are also the default deployment destinations if you omit `-DeployDirectory`.

| Launcher | Fixed directory |
| --- | --- |
| `.\run-debug.cmd` | `D:\Games\GOG\Conquest Frontier Wars` |
| `.\run-final.cmd` | `D:\Games\GOG-Final\Conquest Frontier Wars` |

### Troubleshooting

| Symptom | First check |
| --- | --- |
| Build reports that `DACOM.lib` was not refreshed | If you reused an older checkout, move the old `DACOM.lib` and `DACOM.exp` out of `Code\Libs\Static\debug` or `release` for that configuration. Rerun the full build so MSBuild can record its own outputs. |
| PowerShell reports an unexpected `off` or `\|\|` | Run the `.cmd` file by name. Its contents use Command Prompt syntax. |
| Can't open `Conquest.ini` or a game archive | Check the working directory and confirm the test copy contains the installed game's data. |
| Missing material manager or texture interface | Check the DLLs in the deployed `DLL` folder and the matching registrations in both INI sections. |
| Debug fails before the menu while Final starts | Check for the x86 `d3dx9d_43.dll` debug runtime. |
| The launcher returns immediately | Close any running Conquest instance before starting another. Check the launcher's fixed directory. |

## Test the first mission

Start a fresh Terran campaign in each configuration. Use the same difficulty, speed,
camera and zoom when comparing with the original game. Record each result separately.

| Check | What to look for |
| --- | --- |
| Briefing | Let the whole sequence play. A Debug playtest showed an incomplete briefing and an invisible flagship. |
| Transition | Confirm the mission reaches the first controllable frame. A Final playtest closed after the briefing. The cause is still open. |
| Gameplay | Locate and select the opening ship, issue a move order and check the HUD, effects and construction preview. |
| Save and reload | Use a new test slot, quit, relaunch the same build and reload. Compatibility with old retail saves remains unverified. |

For a useful bug report, include the configuration, Git revision from the installed
manifest, Windows version, mission, first visible difference and steps to reproduce.
Distinguish a skipped briefing from a complete one. Keep saves, dumps, traces and
personal paths private.

## Source guide

| Path | Purpose |
| --- | --- |
| [Code/App/Src](Code/App/Src) | Game systems, interface, networking and application DLLs |
| [Code/App/Src/Scripts](Code/App/Src/Scripts) | Campaign projects and mission scripts |
| [Code/App/DInclude](Code/App/DInclude) | Data declarations shared with the game |
| [Code/Libs](Code/Libs) | Engine, renderer, shared headers and libraries |
| [Code/Editor](Code/Editor) and [Tools/ShapeEdit](Tools/ShapeEdit) | Separate editor projects outside the game build. Game Editor needs MFC and has known toolbar and viewport issues. |

[Conquest Source Readme.txt](Conquest%20Source%20Readme.txt) preserves the original
development notes. Use the build steps above for the current projects.

## Contributing

- Start with a reproducible retail comparison. Explain the first difference and how
  the proposed change can be tested in each configuration.
- Check file layouts and campaign DLL calling conventions before changing shared types.
  A matching export name alone cannot establish binary compatibility.
- Rebuild both configurations and the campaign set. State which gameplay checks ran.
- Include the author, date and scope in [MODIFICATIONS.md](MODIFICATIONS.md). Keep
  private notes, generated output and separately obtained game content out of commits.
- Follow [LEGAL.md](LEGAL.md). Preserve the original copyright, license, no-warranty
  and liability notices. Do not seek payment, donations or other consideration for
  the Program, its derivatives, distribution, warranty or support.

Thanks to Fever Pitch Studios for releasing the development source, to the original
game's developers and publishers, and to the community preserving Conquest.

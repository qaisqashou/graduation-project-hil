# ECB-HIL-AI: AI-Assisted HIL Testing for Electronic Control Boards

Graduation project for a safe Hardware-in-the-Loop testing and troubleshooting platform for the Nuova Simonelli Aurelia espresso machine control board.

The project spans **two semesters**. Semester 1 includes the physical HIL rig, machine simulation, logs and AI troubleshooting, plus AI-generated board-emulation code connected through a physical adapter. Semester 2 adds a virtual interface and demonstrates the method on another board using its own data and environment model. The [emulator firmware](docs/aurelia-emulator/07_firmware_build_and_test.md) has passed host tests. Physical comparison and the virtual interface are separate milestones.

## Working HIL bench

**Real board · 19 December 2026.** The operator reports that all functions in the two-group HIL setup work except pump shutoff. **PM stays ON** on both the dashboard and the AC detector LED. [Bench status and evidence](docs/aurelia-hil/10_test_scenarios_and_fault_injection.md#current-bench-status)

| Open this folder | Start here |
|---|---|
| [Dashboard source](hil-dashboard/src/) | Run Vite from [hil-dashboard](hil-dashboard/README.md). [HilContext.jsx](hil-dashboard/src/context/HilContext.jsx) coordinates serial commands and brew sessions. |
| [Arduino Mega firmware](hil_firmware/) | Open [hil_firmware.ino](hil_firmware/hil_firmware.ino) with [FlowPulse.h](hil_firmware/FlowPulse.h) in the same folder. |

## Project resources

| Area | Contents |
|---|---|
| [Project planning](docs/project/) | Start with the [project overview](docs/project/PROJECT_OVERVIEW.md) and [two-semester scope](docs/project/TWO_SEMESTER_SCOPE.md). The proposal and meeting notes are in the same folder. |
| [Aurelia hardware and testing](docs/aurelia-hil/README.md) | The [selected wiring map](docs/aurelia-hil/20_current_wiring_map.md), [connection audit](docs/aurelia-hil/CIRCUIT_CONNECTIONS.md), Quartus drawings, measurements and test scenarios. |
| [Reference materials](docs/references/) | Original manufacturer manuals, searchable transcripts and bench photos. |
| [Presentations](docs/presentations/) | [First presentation](docs/presentations/ECB-HIL-AI_First_Presentation.pptx) and [second presentation](docs/presentations/ECB-HIL-AI_Second_Presentation.pptx). The PDF export and university template are local files. |
| [Other projects](other-projects/) | Standalone simulator demos, second-board emulator and local bench archives. |

Generated diagram and presentation drafts go in `output/`. Temporary analyses and extracted video frames go in `tmp/`. Git ignores both directories.

## Run the HIL dashboard

```bash
cd hil-dashboard
npm ci
npm run dev
```

Then open the local URL printed by Vite.

## Team Workflow

1. Create a branch for each task.
2. Commit small, clear changes.
3. Open a pull request before merging to `main`.
4. Do not commit `node_modules`, build output, temporary files, or private credentials.

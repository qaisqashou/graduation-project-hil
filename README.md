# ECB-HIL-AI: AI-Assisted HIL Testing for Electronic Control Boards

Graduation project for a safe Hardware-in-the-Loop testing and troubleshooting platform for the Nuova Simonelli Aurelia espresso machine control board.

The project spans **two semesters**. Semester 1 includes the physical HIL rig, machine simulation, logs and AI troubleshooting, plus AI-generated board-emulation code connected through a physical adapter. Semester 2 adds a virtual interface and demonstrates the method on another board using its own data and environment model. These additions are planned deliverables.

## Where to find things

| Area | Contents |
|---|---|
| [Project planning](docs/project/) | Start with the [project overview](docs/project/PROJECT_OVERVIEW.md) and [two-semester scope](docs/project/TWO_SEMESTER_SCOPE.md). The proposal and meeting notes are in the same folder. |
| [HIL dashboard](hil-dashboard/README.md) | The React application for serial communication with the Arduino, machine controls, test scenarios and logs. |
| [Arduino firmware](hil_firmware/hil_firmware.ino) | The Mega sketch that drives the relay and flow signals and reads the detector inputs. |
| [Aurelia hardware and testing](docs/aurelia-hil/README.md) | The [selected wiring map](docs/aurelia-hil/20_current_wiring_map.md), [connection audit](docs/aurelia-hil/CIRCUIT_CONNECTIONS.md), Quartus drawings, measurements and test scenarios. |
| [Reference materials](docs/references/) | Original manufacturer manuals, searchable transcripts and bench photos. |
| [Presentations](docs/presentations/) | The editable project presentation. The PDF export and university template are local files. |
| [Simulator prototypes](prototypes/) | Two standalone demos, each with its own run instructions. [Original](prototypes/simulator-original/README.md) · [Revised](prototypes/simulator-revised/README.md) |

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

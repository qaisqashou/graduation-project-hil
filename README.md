# ECB-HIL-AI: AI-Assisted HIL Testing for Electronic Control Boards

Graduation project for a safe Hardware-in-the-Loop testing and troubleshooting platform for the Nuova Simonelli Aurelia espresso machine control board.

The project combines:

- Project research and requirements documentation.
- Reference photos and technical PDFs.
- A React/Vite espresso machine simulator prototype for early testing only.
- Hardware interface and testing notes for the HIL system.

## Main Documents

- `PROJECT_OVERVIEW.md` explains the full project scope for new teammates.
- `doc/aurelia-hil/README.md` links the detailed HIL documentation.
- [Canonical wiring map](doc/aurelia-hil/20_current_wiring_map.md) defines the current/original relay, detector, PC817 and power connections.
- `nuova-simonelli-react-simulator/README.md` explains how to run the simulator prototype.

## Run The Simulator

The current frontend is a temporary prototype/demo. It is included to show the project idea and test interactions, but it is not the final frontend that will be used in the finished system.

```bash
cd nuova-simonelli-react-simulator
npm install
npm run dev
```

Then open the local URL printed by Vite.

## Team Workflow

1. Create a branch for each task.
2. Commit small, clear changes.
3. Open a pull request before merging to `main`.
4. Do not commit `node_modules`, build output, temporary files, or private credentials.

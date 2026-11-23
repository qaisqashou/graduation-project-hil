# ECB-HIL-AI: AI-Assisted HIL Testing for Electronic Control Boards

Nuova Simonelli Aurelia simulator prototype.

Interactive React/Vite prototype with a CSS-built espresso machine model.

## Prototype Status

This frontend is a temporary test/demo interface. It is included to show the current project idea and experiment with machine interactions, but it is not the final frontend that will be used in the finished system.

## Run

```bash
npm install
npm run dev
```

Then open the local URL printed by Vite.

## What is interactive

- Click the physical buttons directly on the drawn machine.
- Utility keypad: power, fill boiler, heating, settings.
- Group 1 and Group 2: 30 ml, 60 ml, 90 ml, manual, stop.
- Simulated pump, group solenoid, brew timer, water flow, boiler temperature and level.
- The machine body, panels, group heads, wands, gauges, tray and brand plate are generated with React/CSS instead of using the reference photo.

## Important

The exact button meanings are approximate from the supplied reference. They can be changed in `src/App.jsx` in the `GROUP_PROGRAMS` and `UTILITY_BUTTONS` arrays to match the real machine.

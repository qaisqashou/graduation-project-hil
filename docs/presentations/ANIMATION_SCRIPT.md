# Who Pressed Stop?

**ECB-HIL-AI · A graduation project story**\
**English · 2D animation · 16:9 · Target runtime 5:00**

Four months of work for a five-second shot of espresso. The coffee exists only on a screen. The board deciding when to stop is the real thing.

## How to play it

**Narrator** is a student telling a friend what happened. Tell the embarrassing parts with complete confidence. Slow down when something finally makes sense. **Teammate** is the one person in the lab who asks the obvious question. One performer can read both parts.

Use two drawings of the same student. Against white, draw the narrator with a few ink lines, a crooked fringe and a rust-colored hoodie. Give the teammate square glasses and a green shirt. In the lab, give the student hands, tired eyes, a pencil behind one ear and a little more detail than the situation deserves. Cut between the two on the same gesture. Save the most elaborate close-ups for the least dignified moments.

Only the blockquotes are spoken. The dialogue and sight gags are dramatized. The test results come from the team's bench notes. Keep the chipped cup on the desk, well away from the electronics.

## Recording script and storyboard

### 00:00–00:16 | The interrogation

*Open on two thin streams of espresso. Both stop mid-pour. Cut straight to two students staring at each other across a laptop. No music.*

> **Teammate** — Did you press Stop?

> **Narrator** — No. Did you?

> **Teammate** — No.

*Both raise their hands like suspects. Hold. They erupt in cheers. Pull back just far enough to reveal the coffee was on the laptop. A real cup sits empty beside it.*

> **Narrator** — That's us celebrating the best espresso we made all semester. Here. Have a look.

*Tip the dry cup toward the camera. The title appears inside it. Start a light beat on the cup hitting the desk.*

### 00:16–00:40 | One small part

> **Narrator** — Say you press the coffee button and nothing comes out. What's broken?

> **Teammate** — The pump?

> **Narrator** — Maybe. Or a valve. Or the board that controls them. A bad sensor can make a good board look broken. For our graduation project, we wanted to test the board all by itself. Could we leave the rest of the machine behind?

*On white, a tiny student pushes a huge café machine through a doorway. It wedges. The student takes out a ruler, measures the doorway, then measures the board. Slip the board through. Leave the machine stuck there.*

**On screen** · Nuova Simonelli Aurelia Plus · Real control board

### 00:40–01:04 | August, the first clue

> **Narrator** — In August, we powered up the board with its display. It lit up. Great start. About a minute and a half later…

*Cut to the physical display. Hold `REFILL ERROR` for a beat.*

> **Teammate** — Refill what?

> **Narrator** — Exactly. The board had asked for water. It was waiting for a sensor to say the boiler was full. And where was the boiler?

*Reverse angle. The machine is still wedged there. A hand reaches in and circles the boiler in red pencil.*

### 01:04–01:28 | The heating equipment

> **Narrator** — We needed to learn how the machine talks back. We traced wires, read manuals, took measurements. To warm up the temperature sensor, we used this.

*Reveal a hand. Rotate it slowly under a showroom spotlight. Pull back to show the disconnected sensor between two fingers and a meter on the desk.*

> **Narrator** — My hand. After a minute, the sensor's resistance had dropped. That gave us an idea. We could switch between two resistors to tell the board “hot” or “cold.”

*The notebook reads `181 → 163.5 kΩ`. Match the two ends of the sensor to two selectable resistor symbols marked COLD and HOT. The readings stay in the notebook.*

### 01:28–01:52 | The rest of the machine

> **Narrator** — Piece by piece, we built a virtual espresso machine on a laptop. We kept the real board on the bench. An Arduino Mega carries messages between them. Isolated circuits keep the board's high voltage away from the Arduino and laptop. Now, when the board asks for water, we can answer. That's hardware-in-the-loop.

*Build the whole scene from three objects. Board on the left, protected interface and Mega in the middle, laptop on the right. An amber refill request crosses to the laptop. The student sets the simulated level to FULL. A blue “full” message travels back through the interface. The narrator joins the ends of a hand-drawn loop.*

**On screen** · Hardware-in-the-Loop (HIL)

### 01:52–02:21 | Follow one click

> **Narrator** — See those two sets of spouts? The left one's called Group One. I click “Single” on our dashboard. A relay copies that button press on the real board.

*On the dashboard, show `READY` over Group 1. Match the cursor to the relay. Click once. The student's hand moves away from the mouse.*

> **Narrator** — When our detectors see both the valve and pump signals, we simulate flowing water. Normally, a flowmeter sends electrical pulses as water passes through. Our Arduino sends those pulses instead. The board counts them to know when to stop.

*Follow two amber arrows out of the board. Cut inside an imagined pipe. A tiny wheel turns, leaving a trail of blue ticks. Erase the pipe and wheel. Keep the ticks moving back through the isolated interface. Turn a few into audible taps.*

### 02:21–02:45 | The world's longest single

> **Narrator** — That's the version I wish we'd built the first time.

*Smash cut to the Aurelia display. `DOSER ERR. GR.1`.*

> **Narrator** — We got a flow error almost immediately. We changed the electronic switch carrying the pulses. The error disappeared.

> **Teammate** — Fixed it.

*A scrap of bench tape reads `PC817 → LCA710`. The teammate leans back. A clock races ahead. Same pose, longer beard. Freeze at about two minutes.*

> **Narrator** — Two minutes later… delivery error.

> **Teammate** — I would like to withdraw my previous statement.

### 02:45–03:12 | Three seconds

> **Narrator** — We found a clue in our code. The Arduino would stop sending pulses after three seconds unless the laptop asked it to keep going. Guess how many reminders we sent.

*On white, the narrator cups an ear. Two beats of silence.*

> **Narrator** — Zero. That could explain the timeout. We added a reminder every second. Then we removed our four-second timer. If our own code stopped the shot, whose decision were we testing?

*Draw the possible failure in pencil, labeled `Our theory`. Cut to black. Only the narrator's eyes and a few pulse marks remain. The marks trail off at three seconds. On the revised strip, a tiny student stamps “KEEP GOING” once a second while both signals are live. Faster blue ticks run underneath. A hand peels the old `STOP AT 4 s` sticker off the Single button.*

### 03:12–03:35 | December, hands up

> **Narrator** — December. Same button. Watch our hands.

**03:16–03:21 · Five seconds in real time.** Lock the camera. One click, then both pairs of hands stay in frame, clear of the controls. Repeat the opening angle, now wide enough to see the virtual pour and the actual bench. Under it, a soft flutter of pulses. The Group One valve indicator goes dark. The flutter cuts out. No countdown, score or dialogue.

> **Teammate** — Did you press Stop?

> **Narrator** — Nobody did. We supplied the pulses. The board decided when to stop. About five seconds on that run. We checked the real display. No error.

*Replay the opening cheer from the reverse angle. They bump shoulders, hands still in the air.*

### 03:35–03:57 | Let's break it again

> **Teammate** — Do it again. This time, make it fail.

> **Narrator** — In August, that was our only setting. Now we can choose the fault. Same button, same starting conditions. We hold back the pulses, watch for the alarm, then compare the logs. And we can repeat that test whenever we want.

*Label the next shot `Test plan`. Split the screen horizontally. Keep normal flow above and select `G1 No Flow` below. Replay the same click on both halves. Only the top row sends blue ticks. Put a question mark over the second display. Leave room for the operator to record what actually happens.*

### 03:57–04:15 | One light ruins the party

> **Narrator** — See that pump light? Even after the valve signals went dark, it stayed on. The dashboard agreed.

> **Teammate** — So the pump's still running?

> **Narrator** — There's no pump on this bench. Both indicators rely on one detector. We're still investigating that signal.

*Zoom into the narrator's eyes. Reflected in each is the same amber dot. Pull back to one detector feeding the dashboard. Cut to an empty space marked PUMP.*

### 04:15–04:29 | The missing button

> **Teammate** — Do we have a button for “Why?”

> **Narrator** — Our dashboard uses rules to suggest what to check. We want AI to explain each suggestion and point to the evidence in the log.

*The teammate draws a giant WHY? key on a sticky note and sticks it beside the real `Rule-based` badge. A pencil sketch labeled `Planned` underlines the relevant log entries.*

### 04:29–04:50 | Switch seats

> **Narrator** — We also flipped the question. Could we simulate the board, too? With AI's help, we wrote an emulator for some of its decisions. It passed a hundred and fifty software tests. Next we'll compare its decisions and timing against fresh recordings from the real board.

*Keep the virtual machine in place. Flip between two separate drawings, one with the Aurelia board and one with the emulator in its seat. Show `150 software tests passed`. Slide two timelines under a magnifier. Leave the comparison blank. In the notebook margin, sketch `Semester 2 plan · Virtual interface + a second board`.*

### 04:50–05:00 | The order

*Back on white. Same cup. Same chip.*

> **Teammate** — So… can I get a double?

> **Narrator** — Sure.

*Slide a second empty cup into frame. Two ceramic clinks. Hold on the teammate's face. Drop the beat and give the end card the last four seconds.*

**ECB-HIL-AI**\
**AI-Assisted HIL Testing for Electronic Control Boards**\
*Nuova Simonelli Aurelia Plus · Graduation project*

---

## Production notes

- **Pacing.** Let the narrator talk straight to the viewer between reenactments. Use [the reference animation by Muhannad Al-Hajj](https://youtu.be/0XAZOuvcezU?si=DnkN0tEnYwdCQ8Ms) for the shift in drawing detail. The first 20 seconds move from a tiny figure on white to a fully drawn scene. Around 02:05–02:25, the background drops to black and a pair of eyes carries the reaction. Give our three-second discovery the same space to breathe.
- **Sound.** Use the relay click for the press, a quick flutter for the pulse train and a much slower stamp for each laptop reminder. The flutter is a sound effect. Keep the lab free of pump noise.
- **Visual continuity.** Use the [board photo](../aurelia-hil/21_main_board_photo.png) and [dashboard machine image](../../hil-dashboard/src/assets/espresso-machine.png) as drawing references. Stage the lab shots as reenactments with today's dashboard artwork. Keep the real display separate from the laptop. Draw every signal passing through the protected interface.
- **Read-through.** Record “Did you press Stop?” once and reuse the take. Leave the five-second pour uncut. If the read runs long, shorten the doorway gag or the clock montage first.

### Fact checks for the edit

| Moment | What the picture should establish |
| --- | --- |
| [August startup and sensor checks](../aurelia-hil/10_test_scenarios_and_fault_injection.md#observed-test-results) | The refill error appeared after about 92 seconds in one startup check. The resistance readings came from warming a disconnected probe by hand. |
| [Group 1 brew](../aurelia-hil/10_test_scenarios_and_fault_injection.md#group-1-bench-result) | The operator reported an early alarm, a later timeout and finally an automatic finish with a clear display. The missing reminders are a plausible explanation. The original run lacks a synchronized recording. |
| [Dashboard](../../hil-dashboard/src/context/HilContext.jsx) and [Mega](../../hil_firmware/FlowPulse.h) | The dashboard renews flow about once per second. The Mega generates roughly 18.5 pulses per second and stops after three seconds without renewal. The old four-second timer belonged to the dashboard's Single button. Revision `8a2b01c` handed Group 1 dosing to the board. Five seconds was the duration of one observed shot. |
| [Logs](../../hil-dashboard/src/components/Logs.jsx) and [pump status](../aurelia-hil/10_test_scenarios_and_fault_injection.md#current-bench-status) | Show `NEEDS REVIEW` for the automatic dose if the result is visible. A person checked the real display. Leave `PM` lit when the Group 1 valve signal goes off. The pump motor was disconnected. |
| [Diagnostics](../../hil-dashboard/src/components/AIDiagnostics.jsx), [emulator tests](../aurelia-emulator/08_group1_five_buttons.md) and [roadmap](../project/TWO_SEMESTER_SCOPE.md) | The current diagnostics use rules. The emulator covers selected behaviors including all five Group 1 buttons and hot water. The 150 tests ran on a computer. Physical comparison on separate hardware, a virtual interface and another board with its own data remain future work. |

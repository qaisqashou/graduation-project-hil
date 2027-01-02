# Who Pressed Stop? (version 2)

**ECB-HIL · A graduation project story**\
**English · 2D animation · 16:9 · Runtime 4:23**

Four months of work for a five-second shot of espresso. The coffee exists only on a screen. The board that decides when to stop is the real thing.

## How to play it

The film has three characters, one for each member of the team. All three are drawn from the team's photos and keep the same face, hair and clothes in every shot.

- **Narrator**: curly dark hair, black-frame glasses, full beard, olive overshirt. Tells the story, including the embarrassing parts, with complete confidence.
- **Teammate 1**: glasses pushed up into the hair, moustache and goatee, open black shirt over a white tee, wristwatch. Commits to a theory early and regrets it later.
- **Teammate 2**: thin-frame glasses, long brown beard, navy shirt. Says little, and always asks the obvious question.

Only the blockquotes are spoken. The dialogue and sight gags are dramatized. The test results come from the team's bench notes. Keep the chipped cup on the desk, well away from the electronics.

## Script and storyboard

### 00:00–00:18 | The interrogation

*Close on two streams of espresso falling from the spouts into a cup. Both stop mid-pour. Cut to three people staring at each other across a laptop. No music.*

> **Teammate 1**: Did you press Stop?

> **Narrator**: No. Did you?

> **Teammate 2**: Don't look at me.

*Six hands go up like suspects. Hold. Then they erupt in cheers. Pull back to reveal that the coffee was on the laptop. A real cup sits empty beside it.*

> **Narrator**: That's us, celebrating the best espresso we made all semester. Here. Have a look.

*The narrator tips the dry cup toward the camera. The title is inside it. The music starts as the cup lands.*

### 00:18–00:42 | One small part

> **Narrator**: Say you press the coffee button, and nothing comes out. What's broken?

*The narrator presses the button on a full-size machine. One drip.*

> **Teammate 1**: The pump?

> **Teammate 2**: The valve?

> **Narrator**: Could be. Or the board that controls them. And one bad sensor can make a good board look broken.

*Each teammate holds up a suspect. The board drops in between them, wired to both. Stamp: `BROKEN?`*

> **Narrator**: Testing that board normally takes the whole machine. Mains voltage. A hot boiler. Water under pressure.

*Three warnings land on the machine, one on each phrase.*

> **Narrator**: For our graduation project, we wanted to do it on a desk.

*The two teammates push the machine through a doorway. It wedges. The narrator walks past them holding only the board.*

**On screen** · Nuova Simonelli Aurelia Plus · Real control board

### 00:42–01:01 | August, the first clue

> **Narrator**: In August, we powered up the board with its display. It lit up. Great start.

> **Narrator**: About a minute and a half later…

*A stopwatch runs. Cut to the display. Hold `REFILL ERROR`.*

> **Teammate 2**: Refill what?

> **Narrator**: Exactly. The board had asked for water. It was waiting for a sensor to say the boiler was full.

*The board asks “full yet?” along a wire that ends at nothing.*

> **Teammate 1**: And where's the boiler?

*The machine is still stuck in the doorway. A red pencil circles the boiler.*

### 01:01–01:26 | The heating equipment

> **Narrator**: So we had to learn how the machine talks back. We traced wires, read manuals, took measurements.

*Three panels: a wire traced with a finger, a manual, a meter on the board.*

> **Narrator**: And to warm up the temperature sensor, we used precision heating equipment.

*A dark stage and one spotlight. The sensor lies on a cushion. The stage opens, the cushion sinks and a hand rises on a gold stand, turning slowly. Caption: `PRECISION HEATING EQUIPMENT`, then `handmade`.*

> **Teammate 1**: That's your hand.

> **Narrator**: It worked! After a minute, the sensor's resistance had dropped. That gave us an idea.

*Close on the disconnected sensor between two fingers. The meter falls from `181` to `163.5 kΩ`.*

> **Narrator**: With two resistors and a switch, we could tell the board: cold… or hot.

*Pencil sketch of the two resistors and the switch. The switch flips on each word.*

### 01:26–01:56 | The rest of the machine

> **Narrator**: So, piece by piece, we built the rest of the machine on a laptop. The board on the bench is real.

*Machine parts drop onto the laptop screen until the machine is complete. Swing to the bench. A finger taps the board. Stamp: `REAL`*

> **Narrator**: An Arduino Mega carries messages between them, and isolated circuits keep the board's high voltage away.

> **Teammate 2**: So who did all the code and the wiring?

*Teammate 2 holds up two fistfuls of wires.*

> **Narrator**: The code and the circuit connections were done by AI, using skills.

*Code types itself on one side while wires plug themselves in on the other. Three skill cards slide in.*

> **Teammate 1**: And us?

> **Narrator**: We build it, measure it, and test it.

*One panel each: assembling the circuit, reading the meter, clicking the test.*

> **Narrator**: Now, when the board asks for water, we can answer. That's hardware in the loop.

*“full?” travels to the laptop. “full!” travels back. The two arrows close into a loop.*

**On screen** · Hardware in the Loop

### 01:56–02:23 | Follow one click

> **Narrator**: Follow one click. I press Single on our dashboard. A relay copies that press on the real board.

*Mouse click. Cut inside the relay: the coil pulls the lever and the contacts close.*

> **Narrator**: When our detectors see both the valve and the pump signals, we simulate flowing water.

*Two lights come on. The coffee on the laptop starts to pour.*

> **Narrator**: In the real machine, a flowmeter sends electrical pulses as the water passes through. Our Arduino sends those pulses instead.

*Cut inside a pipe. A small wheel turns and sends pulses to the board. A hand rubs out the pipe with an eraser. The Arduino takes its place and the same pulses keep arriving.*

> **Teammate 1**: So we're lying to it?

> **Narrator**: Very accurately. The board counts them, to know when to stop.

*The board makes tally marks. At the last one it raises a STOP sign.*

### 02:23–02:46 | Two errors

> **Narrator**: That's the version I wish we'd built the first time.

*Smash cut to the display: `DOSER ERR. GR.1`*

> **Narrator**: We got a flow error almost immediately. So we changed the electronic switch carrying the pulses. The error disappeared.

*A hand lifts out the `PC817` and plugs in the `LCA710`. The display clears.*

> **Teammate 1**: Fixed it.

*Thumbs up. The clock races, the sun rises and sets, the beards grow.*

> **Narrator**: Two minutes later… delivery error.

*`ERR.DELIV. GR.1`*

> **Teammate 1**: I would like to withdraw my previous statement.

### 02:46–03:12 | The reminder nobody sent

> **Narrator**: Then we found a clue in our code. The Arduino stops sending pulses after three seconds, unless the laptop tells it to keep going.

*A finger finds the line in the code. On the timeline, the pulses stop at three seconds. A “keep going” message starts them again.*

> **Narrator**: Guess how many reminders we sent.

*Lights out. Three pairs of eyes. Crickets. The eyes look at each other.*

> **Narrator**: Zero.

> **Narrator**: That could explain the timeout. So we added a reminder, every second. Then we removed our own four-second timer.

*“keep going” now arrives every second. A hand takes the egg timer labelled `our timer` off the desk.*

> **Narrator**: Because if our code stops the shot, whose decision are we testing?

*The STOP sign leaves `our code` and settles on `the real board`.*

### 03:12–03:36 | December, hands up

> **Narrator**: December. Same button. Watch our hands.

**03:15–03:20 · Five seconds in real time.** One click, then six hands stay in the air in front of the laptop and the board. A stopwatch runs. The valve light goes out and the coffee stops. No music and no dialogue.

> **Teammate 1**: Did you press Stop?

> **Narrator**: No. Did you?

> **Teammate 2**: Nobody did.

> **Narrator**: We supplied the pulses. The board decided when to stop. About five seconds on that run.

> **Narrator**: We checked the real display. No error.

*The opening cheer again, this time with confetti and coffee beans.*

### 03:36–03:53 | Make it fail

> **Teammate 1**: Do it again. This time, make it fail.

> **Narrator**: Now we can choose the fault. Same button, same start. But this time, we hold back the pulses, and watch what the board does.

*Pick `No flow` in the test list. Split screen: the same press above and below. Below, a hand blocks the pulses. Two heads rise to watch the board.*

> **Teammate 2**: So we're breaking it on purpose.

> **Narrator**: That's the whole point. And we can repeat it whenever we want.

*Run 1, run 2, run 3.*

### 03:53–04:12 | Can a copy make the same decisions?

> **Narrator**: Then we flipped the question. Could a copy make the same decisions? So we built an emulator of the board.

*The board flips over. An empty outline waits beside it. An Arduino drops in, labelled `EMULATOR`.*

> **Narrator**: It passed a hundred and fifty software tests. Then we put it next to fresh recordings from the real board.

*A wall of ticks fills up to 150. Two paper strips run side by side, one from the real board and one from the emulator: button, valve, flow pulses.*

> **Teammate 2**: And?

> **Narrator**: Same decisions. Same timing. Just as we expected.

*The strips slide on top of each other. Stamp: `MATCH`*

### 04:12–04:23 | The order

> **Teammate 1**: So… can I get a double?

> **Teammate 2**: Make that two.

> **Narrator**: Sure.

*Three empty cups meet in the middle. Clink. Caption: `still empty`.*

**ECB-HIL**\
**Hardware-in-the-Loop Testing for Electronic Control Boards**\
*Nuova Simonelli Aurelia Plus · Graduation project*

---

## Before you show it

**File the comparison result.** The film says the emulator matched the real board in decisions and timing, as the team asked. The project does not hold that result yet: the [emulator status table](../aurelia-emulator/08_group1_five_buttons.md) still lists most real-board comparisons as pending. Add the recorded runs so that you can answer when someone asks how close the match was. The film gives no figures.

**Know what the no-flow scene claims.** It shows how the test works. It does not say what the board did, because no result for `G1_NO_FLOW_001` has been recorded. If you run it, a line with the real outcome would make this scene stronger.

## Fact checks

| Moment | What it rests on |
| --- | --- |
| Refill error after about a minute and a half | Measured once, at about 92 seconds ([evidence E07](../aurelia-emulator/01_evidence.md)). |
| The hand-warmed sensor | Measured with the sensor disconnected: 181 kΩ, then 163.5 kΩ after 60 seconds ([observed results](../aurelia-hil/10_test_scenarios_and_fault_injection.md#observed-test-results)). |
| Flow error, new switch, delivery error at two minutes | Reported by the operator ([Group 1 bench result](../aurelia-hil/10_test_scenarios_and_fault_injection.md#group-1-bench-result)). The display wording comes from evidence E27. |
| Three-second limit and one-second reminder | In the code: `HOST_TIMEOUT_MS` in [FlowPulse.h](../../hil_firmware/FlowPulse.h) and `FLOW_KEEPALIVE_MS` in [HilContext.jsx](../../hil-dashboard/src/context/HilContext.jsx). The narrator says “could explain” because the original run has no synchronized recording. |
| The December shot | Reported by the operator on 17 December 2026: the shot ended by itself after about five seconds, with no error on the display. It is one run. The `MACHINE READY` text on the drawn display stands for “no error”. |
| 150 software tests | Run on a computer on 28 December 2026, with no failures ([test results](../aurelia-emulator/08_group1_five_buttons.md)). |
| Same decisions, same timing | Stated by the team. See “Before you show it”. |
| Code and circuit connections done by AI, using skills | Stated by the team. The three skill cards name skills installed in the project: `arduino-cli-skill`, `systematic-debugging` and `webapp-testing`. |

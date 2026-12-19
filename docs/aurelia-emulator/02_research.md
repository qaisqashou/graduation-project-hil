# Aurelia Emulator Research — Slice 1: Group 1 Button 1

> **Bench update - 17 December 2026.** The root dashboard now renews flow once per second and lets the Aurelia end G1 Single. The operator reports normal delivery through the LCA710 with no alarm. Earlier PC817 and timing references below describe the emulator study. See the [current bench result](../aurelia-hil/10_test_scenarios_and_fault_injection.md#group-1-bench-result).

> Project: **ECB-HIL-AI: AI-Assisted HIL Testing for Electronic Control Boards**
> Board under test: Nuova Simonelli Aurelia Plus `04900714 / 8NS00714` (2-group machine)
> Compiled 2026-11-27. Input: [01_evidence.md](01_evidence.md) §9-A and §9-B, and the evidence rows they cite.
> Method: local transcripts in `docs/references/transcripts/` were read first. Public sources were then searched with generic technical queries only. No project text, trace or personal detail was put into a query or URL. Downloaded PDFs were read as text; SHA-256 prefixes are listed in §9.

## Direct answer

| # | Gap | Answer | Controller parameter impact |
|---|---|---|---|
| 1 | Key 5 function / stop during dose | Key 5 is the group's **"continuous coffee" key** in every Nuova Simonelli 4-dose keypad found (manufacturer). The BTN20 matrix (four keys on pin 5, one key alone on pin 7) fits that, but which physical key pin 1↔7 closes is inferred. **No public Nuova Simonelli manual states what stops a running volumetric dose in normal use.** In programming mode, the Aurelia (I) Vip Plus ends the sample delivery with the **same coffee key**, while the Aurelia V and Aurelia II end it with the **continuous key**. | No value can be set. Keep "stop" behaviour as a bench-determined option (same key / key 5 / any key / ignored). |
| 2 | Pulses per cc; key-1 default dose | **Pulses per cc for 04900027 "FH12": not found** in any primary source. Default doses are published only for the Aurelia V (and Aurelia II V, Appia II): **40 / 60 / 50 / 85 cc** for 1-short / 2-short / 1-long / 2-long. The Aurelia Plus manual says only "VOLUME C.C:" followed by the factory value, with no number. | Dose = 40 cc only if key 1 is "1 short coffee" and the Plus uses the V defaults (both unconfirmed). Pulse count N = 40 × K, with K unknown. Do not hard-code it. |
| 3 | Outcome after DOSER ERROR | Original Italian (Aurelia II Digit, 2012): "*Se l'erogazione non è interrotta manualmente si arriva al blocco di tempo limite (120 sec.)*", i.e. **delivery continues until the 120 s time-limit cut-off unless stopped by hand**. At 120 s, DELIVERY ERROR is shown and the continuous key flashes. The 3 s rule is "no pulses within the first three seconds from delivery start" (Aurelia V wording: "*il dosatore non invia impulsi*"). | Design intent: `T_noflow = 3 s` (error only, outputs stay on) and `T_max = 120 s` (outputs off, DELIVERY ERROR). Neither has been measured on 04900714. |
| 4 | Flowmeter input electrical characteristics | **No primary Nuova Simonelli or Gicar datasheet found.** A comparable public datasheet (Digmesa FHKSC) describes an NPN open-collector Hall output that needs a pull-up, saturates below 0.7 V, sinks at most 20 mA and gives a ~50 % duty square wave. On the board, pin 27 measured +12.11 V and DOS1 idled at 11.43 V (E06), which fits a pulled-up open-collector input. Threshold and minimum pulse width: not found. | Pull-up inferred at **≥ ~0.85 kΩ** (see §4). The threshold stays a bench parameter. |
| 5 | Interface modules | **"817 Module":** a public reverse-engineering write-up gives **3 kΩ in series with the collector/output terminal (not a pull-up)**, 3 kΩ plus a red LED on the input, and a **per-channel jumper that links input G to output G**. That matches E14/E15 quantitatively. **AC detector:** seller pages say output **LOW when 220 V is present**, but PNP/high-level variants also exist. **Relay board:** low-level trigger, input-LED drive about 15–20 mA per channel, JD-VCC jumper (seller documents of the same design family). | The PC817 module as built cannot pull DOS1 low through its 3 kΩ series resistor (explains 11.4 → 8.9 V). |
| 6 | Arduino facts | Mega 2560 auto-resets when software opens the port (DTR → 100 nF → RESET), and the bootloader then runs for about 0.5 s. During reset all AVR I/O pins go tri-state. `INPUT_PULLUP` = **20–50 kΩ** (ATmega2560 and ATmega328P). Absolute maximum **40 mA per pin, 200 mA per VCC/GND pin**, with port-group sums. External interrupts: **Uno D2, D3; Mega D2, D3, D18, D19, D20, D21**. | Every port open releases all HIL relays for at least the reset plus bootloader time, then the sketch restores defaults (cold, LP not full). |

## 0. Already local (not re-reported as new)

These were already in [01_evidence.md](01_evidence.md) from the local transcripts. They are used here only for comparison.

- [Aurelia User Manual transcript](../references/transcripts/Aurelia%20User%20Manual.md) (Vip Plus / V / Esse, English): §9 Aurelia Plus machine function messages, L1319–1321 (printed p. 60): DOSER ERROR 3 s, the 120 s "blocked" sentence, DELIVERY ERROR, LEVEL ERROR 90 s (E19, E20). §6.3 L643 (p. 48): a brew activates the pump and opens the unit's valve (E21).
- Same transcript, items **not** extracted into 01_evidence and relevant here:
  - §7.2 Programming Aurelia Vip Plus, L758–772 (p. 51): "Press the coffee key you wish to program; the display will read: `VOLUME C.C:` Followed by the dose amount already set by the manufacturers … By pressing the coffee key you want to program, delivery will be started up … then press the coffee key you want to program again."
  - §7.3 Programming Aurelia V, L1086–1095 (p. 55): during V programming, "press the continuous key. The delivery will stop and the chosen dose key will turn off". Access by holding the first unit's continuous key for 5 s (L1093). **E21 cites L1086–1093, which is the V section, not the Plus.**
  - §7.3, L1161–1172 (p. 56): Aurelia V standard doses "40 cc 60 cc 50 cc 85 cc 9 sec. 0 sec.". Restored by holding the first unit's continuous key ≥ 8 s (L1166).
  - §7.2 Grinding control (Vip Plus), L1018–1048 (p. 53–54): maximum time "00-40" s for a sample of 10 cc (single) / 30 cc (double). Too fast gives COARSE GRINDING; "00-40" disables the function.
  - §7.2 note, L889 (p. 52): programming selections time out after two minutes, then `ERROR`.
- [2008 parts list transcript](../references/transcripts/Aurelia%202008-02-12.md) L306, L332: `04900714 CENTR. AURELIA PLUS 3/4 GR — MAIN ELECTRONIC UNIT AURELIA PLUS`. The drawing labels "2 GR PLUS - 049000713". `04900027 DOSATORE VOLUMETRICO OTT. — FLOWMETER` ("OTT." = ottone, brass). See §7.
- [2023 price list transcript](../references/transcripts/732676111-Simonelli-Group-Part-Price-List-2023.md) L821–822, L867: `04900027 Flow Meter FH12`; `04900026 Flowmeter 1/4-1/4 Gas 2.8x0.5 NSF (previously 04900027)`; `04900714.T Main Electronic Unit Aurelia Plus 2/3/4/ Group w/Timer`.

## 1. Gap 1 — Group key 5 and stopping a running dose

### Finding

1. **Key 5 is the continuous key (manufacturer).** Every Nuova Simonelli volumetric keypad found has four dose keys and one "continuous" key per group:
   - Aurelia II (S/V/Digit/T3, March 2012), §6.3, EN p. 56 / IT p. 18: "Press the desired coffee button: 1 small coffee · 2 small coffees · 1 long coffee · 2 long coffees". The continuous key is referred to throughout §7 as each unit's "continuous delivery key".
   - Aurelia Wave Digit-T3 handbook, machine description, p. 21: per-group legend "P6 1 short coffee, P7 2 short coffees, **P8 Continuously coffee**, P9 1 long coffee, P10 2 long coffees" (IT "P8 Caffè continuo").
   - Appia Compact (Ed. 04), EN key legend p. 29: "1 1 Espresso key, 2 2 Espressos key, 3 1 Coffee key, 4 2 Coffees key, **5 Continuous coffee key**".
   - Appia II (Ed. 02), Fig. 19, EN p. 33: four dose keys plus "Continuous".
   - The local Aurelia Plus manual always speaks of "the four doses" plus the "continuous delivery key" (L1163, L1093).
2. **Mapping to BTN20 pin 1↔7: inference.** [Doc 15 L685–711](../aurelia-hil/15_arduino_connection.md) puts G1 buttons 1–4 on row line pin 5 and button 5 alone on pin 7. A 4 + 1 layout matches the manuals, but nothing public ties ribbon pin 7 to the continuous key. On the Wave the continuous key is physically in the **middle** (P8), so "button 5" in the project numbering need not be the right-most key.
3. **Stopping a running dose in normal use: not documented.** No owner's handbook found (Aurelia I, Aurelia II, Wave, Appia Compact, Appia II) says whether pressing the running dose key, key 5 or another key during a volumetric delivery stops it. The only related statements are:
   - The doser-error "solution" column says "Interrupt the delivery" (Aurelia V, Appia Compact, Appia II). That implies a manual stop exists but does not name the key.
   - **Programming mode differs by generation.** Aurelia (I) Vip Plus §7.2: "press the coffee key you want to program again" ends the sample delivery (local L766–768). Aurelia (I) V §7.3 and Aurelia II T3/Digit §7.2 end it with the continuous key: "Once you have the required dose press the continuous coffee key to stop pouring" (Aurelia II EN p. 60; IT p. 22, "premere il tasto caffè continuo per arrestare l'erogazione").
   - Hot water and timed steam: "press the button again to stop pouring" (Wave §6.5 p. 35; Aurelia II §6.6–6.7). Same-key-again stop exists in these firmwares for other selections.
4. **Hold-time functions on key 5 (V-type firmware only).** Aurelia V: holding the first unit's continuous key **5 s enters dose programming**, and **≥ 8 s restores standard doses** (local L1093, L1166; Aurelia II EN p. 68–70; Appia II p. 36, "at least 10 seconds"). The Plus enters programming through the programming key and "U" key instead (local §7.2 L731, L748). If the 04900714 firmware shares the V behaviour, a stuck IN8 relay could reprogram doses (inference).

### Applicability to 04900714

The Aurelia (I) Plus manual is the matching document. The Aurelia II, Wave and Appia manuals cover related models with different control units (for example Aurelia II volumetric 2-group board 04900982, 2023 price list L926). They can suggest tests but are not evidence of 04900714 behaviour.

### Confidence

- Key 5 = continuous: **high** as a family convention; **medium** for the BTN20 1↔7 mapping.
- Stop behaviour: **unknown**.

### Conflicts

- E21 (01_evidence) attributes "the continuous key ends programming deliveries" to the Aurelia manual generally. In the Plus section the same coffee key does it; the continuous-key version is the V section (local L1086 vs L766–768).

### Remaining bench test (extends 9-B6, 9-B7)

- **Stimulus.** (a) Idle, `MACHINE READY`, press G1 B5 for 250 ms. (b) G1 B1 delivery with accepted pulses; at ~5 s press G1 B1 again (250 ms). (c) Same; at ~5 s press G1 B5. (d) Same; at ~5 s press G1 B2. Repeat each 3×.
- **Record.**
  - EV1 and PM ground truth: AC pin 1 vs N and pin 5 vs N, each with a rated dummy load. Units: VAC, edge times in ms.
  - Detector outputs: D22 and D26 vs Arduino GND, logic analyser ≥ 10 kS/s.
  - Relay drives: D30 and D34 vs Arduino GND.
  - Display: video with sync marker.
  - Optional: the G1 key-LED lines on BTN20 (isolated channel, V DC). The manuals say key LEDs show "running" and "flashing continuous key" states, which would give a board-side dose state.
- **What distinguishes the alternatives.**
  - (a) EV1 + PM switch on: continuous start key. Nothing happens: stop-only key.
  - (b)/(c)/(d) EV1 off within one press: that key stops. EV1 stays on: that key is ignored. EV1 off then on again: (d) re-selects.
- **Do not** hold IN8 closed for ≥ 5 s until (a) is known.

## 2. Gap 2 — Flowmeter scale and default dose

### Finding

1. **Pulses per cc / per litre for 04900027 "FH12": not found.**
   - Parts Town lists `04900027 Flow Meter, Fh12` as obsolete, replaced by 04900026, with dimensions only and no electrical or K-factor data (seller).
   - A seller listing (Espresso Parts, "Gicar 1/4 standard flowmeter") was seen only as a search-result snippet. It names 04900027 as equivalent and says a different connector may be needed for "(old) Nuova Simonelli" models. The page itself returned HTTP 429, so this is unverified.
   - No Gicar datasheet was reachable. gicar.com returned no pages, and distributor catalogues returned HTTP 403.
2. **Default doses.**
   - The Aurelia (I) Plus §7.2 gives no number: "`VOLUME C.C:` Followed by the dose amount already set by the manufacturers" (local L760–762).
   - Published standard doses for related models, all with the same four values:
     - Aurelia (I) V §7.3 (local L1170): 40 / 60 / 50 / 85 cc, hot water 9 s, steam 0 s.
     - Aurelia II V §7.4, EN p. 70 / IT p. 32: same values.
     - Appia II §7.5, EN p. 36: "1CN 2CN 1CL 2CL — 40 cc 60 cc 50 cc 85 cc".
   - The cc unit is shown on the display, so the firmware converts pulses with an internal constant. That constant is not published.
3. **Comparable sensor only (not the Aurelia part).** Digmesa FHKSC datasheet 932-930x/Vxxxx, Version 01, p. 5: 2-magnet turbine 2382 / 1925 / 1250 pulses per litre for nozzles 1.0 / 1.2 / 2.0 mm. The sheet notes "The number of pulses per litre may differ depending on medium and installation." FHKSC is a low-pressure, suction-side device (−1 to 0.3 bar), unlike an espresso-machine flowmeter under pump pressure.

### Inference (labelled, not a parameter)

- If key 1 = 1 short coffee = 40 cc and K were in the comparable 1.25–2.38 pulses/cc range, a key-1 dose would be about 50–95 pulses.
- At the HIL rate of 18.52 Hz, 50–95 pulses is about 2.7–5.1 s. A real 40 cc espresso takes about 20–30 s, which would be roughly 2–5 Hz.
- On the Plus, a sample faster than the programmed minimum gives COARSE GRINDING if grinding control is enabled (local L1032–1036). The factory setting of that function is unknown.

### Applicability

The default doses come from the Aurelia V and Appia, not the Plus. K is unknown for any Nuova Simonelli part.

### Confidence

- Default 40/60/50/85 cc as a family value: **medium**. For the Plus: **low**.
- K: **none**.

### Conflicts

- Retailers describe 04900026 as a "gas" flow meter. "1/4 Gas" is the Italian name for a BSP pipe thread ("filettatura gas"), so this is a translation artefact, not a gas sensor (inference, high confidence). The 2008 list calls 04900027 "DOSATORE VOLUMETRICO OTT." (brass volumetric doser).

### Remaining bench test (extends 9-B4)

1. **Scale (complete machine, real flowmeter, original wiring).**
   - Stimulus: run G1 key 1 three times, collecting the output in a cup on a scale.
   - Record: sensor pin 26 DOS1 vs pin 25 GND1 on an isolated counter or scope ≥ 10 kS/s (edges, V); EV1-on to EV1-off (s); mass (g ≈ cc).
   - Result: K = edges / cc. Dose = cc, or edges per delivery.
2. **Dose in pulses (HIL).**
   - Stimulus: G1 B1 with accepted pulses at 18.52 Hz and again at 9.26 Hz.
   - Record: count D5 edges, and DOS1 edges on the isolated channel, until EV1 drops.
   - What distinguishes the alternatives: the same pulse count at both rates means volumetric; the same duration means timed.
3. **Display check.** Enter Plus programming (`PROGRAM. DOSES`), press G1 key 1 and read the `VOLUME C.C:` value. This gives the actual factory or current dose without delivering.

## 3. Gap 3 — Board behaviour after DOSER ERROR

### Finding

1. **Italian original** (Aurelia II, March 2012, §10 *Messaggi funzioni macchina Aurelia Digit*, IT p. 37). Columns are display, cause, effect, solution:
   - **ERRORE EROGAZIONE.** Cause: "Raggiunto il tempo limite di erogazione (120 sec.) il dosatore non ha inviato gli impulsi programmati." Effect: "L'indicazione sul display lampeggia così come il tasto "continuo" del relativo gruppo."
   - **ERRORE DOSATORE.** Cause: "Se entro i primi tre secondi dall'inizio erogazione, il dosatore non ha inviato gli impulsi programmati." Effect: "**Se l'erogazione non è interrotta manualmente si arriva al blocco di tempo limite (120 sec.).**"
   - The English page of the same manual (§10, EN p. 75) carries the sentence that also appears in the local Aurelia Plus table (L1320): "If the delivery isn't manually halted, the maximum time limit (120 sec) will be blocked." The English text is therefore a literal rendering of "*si arriva al blocco di tempo limite*", meaning **"it runs until it is cut off at the time limit"**.
2. **Aurelia V table** (§11, IT p. 39 / EN p. 77): "Se entro i primi tre sec. dall'inizio dell'erogazione il dosatore non invia impulsi" — "if within the first three seconds from the start of delivery the doser sends no pulses". Same 120 s effect; solution "Interrompere l'erogazione" (interrupt the delivery). An Appia Life Compact table (manualslib.fr, seen only as a search-result snippet; the page returned HTTP 403) uses the same wording ("non invia impulsi").
3. **Appia Compact** (Ed. 04, §9, EN p. 48): "DOSAGE ERROR — Continuous key flashing and dispensing key lit without flashing … If the delivery isn't manually halted, the maximum time limit (120 sec) will be blocked." The dispensing key stays lit, which fits a delivery that is still running.

### Implied controller rule (design intent)

1. On delivery start, open EV and start PM, then start timers.
2. If no pulse arrives by 3 s, show DOSER ERROR and flash the continuous key. **EV and PM stay on.**
3. A manual stop, the programmed pulse count, or 120 s ends the delivery.
4. At 120 s without the programmed pulses, show DELIVERY ERROR and flash the display and the continuous key. Clear with the RESET key or a group key.

The 120 s cap also applies to a slow delivery that has pulses but does not reach the dose.

### Applicability

The wording is identical across Aurelia (I) Plus (local, English only), Aurelia II Digit and Aurelia V, and Appia. The Italian source found is the Aurelia II Digit manual, not an Aurelia (I) Plus Italian original. **Not measured on 04900714.**

### Confidence

- "Outputs stay on until 120 s" as design intent: **high**.
- As 04900714 behaviour: **unverified**.
- "Three seconds from delivery start": **high**.
- What counts as "pulses sent": **unknown**. The Digit wording "*gli impulsi programmati*" and the V wording "*non invia impulsi*" differ. Whether one pulse is enough is not stated.

### Conflicts

None between sources. This agrees with E19.

### Remaining bench test (extends 9-B5)

1. **No-flow.**
   - Stimulus: G1 B1 with pulses suppressed. Start a stopwatch from the EV1 edge.
   - Record: EV1 and PM ground truth (AC pin 1/5 vs N with dummy loads, VAC edges); D22/D26; display video.
   - What distinguishes the alternatives: DOSER ERR at ≈3 s with EV1/PM on until ≈120 s matches the manual. EV1/PM off at the error is the alternative. Note the message shown at 120 s.
2. **Minimum pulses.**
   - Stimulus: with accepted pulses (see §4), send exactly 1, 2, 3 and 5 pulses in the first 1.5 s, then stop.
   - What distinguishes the alternatives: the smallest count without DOSER ERR is the acceptance threshold.

## 4. Gap 4 — Flowmeter input electrical characteristics

### Finding

1. **No primary Nuova Simonelli or Gicar document** on the DOS input (pull-up, threshold, minimum pulse width) was found. The Aurelia technical manuals listed on third-party sites (manualslib, manualmachine) were blocked (HTTP 403).
2. **Comparable public datasheet** (Digmesa FHKSC 932-930x/Vxxxx, Version 01, p. 2–3; a different manufacturer and a low-pressure model):
   - "Signal connection: Open collector NPN", "Signal voltage: 0 VDC GND (saturation <0.7 V)", "Signal load: max. 20 mA".
   - "Power supply: +3.8 to +24 VDC", "Consumption: <8 mA", "Square-wave output, Duty Cycle ~50%".
   - "There must be a pull-up resistor between power supply + and signal", with an example "+12 VDC Rx=4k7".
3. **Board measurement already on file.** Pin 27 vs 25 = 12.11 VDC; DOS1 (26) vs 25 = 11.43 VDC idle (E06). That fits an open-collector input pulled up to about 12 V on the board.

### Inference (this report, from E12 + E14/E15 + §5)

- The PC817 output path has 3.0 kΩ in series (§5).
- With an open-circuit 11.4 V falling to 8.9 V (E12), a saturated transistor (V_CE(sat) ≈ 0.1 V) gives I ≈ 8.8 V / 3.0 kΩ ≈ 2.9 mA, hence **R_pull-up ≈ 2.5 V / 2.9 mA ≈ 0.85 kΩ**.
- If the transistor was not saturated (likely, see §5), the current was lower, so **R_pull-up ≥ ~0.85 kΩ**.
- A short-circuit current of 11.4 V / R ≤ ~13 mA would bound it from the other side.
- Typical frequency at real espresso flow: about 2–5 Hz if K ≈ 1.2–2.4 pulses/cc (§2 inference).

### Applicability

The datasheet describes the sensor class only. The measured values are from the 04900714 partial setup.

### Confidence

- Open-collector, pulled-up input: **medium-high**.
- Pull-up value: **inferred**.
- Threshold and minimum width: **none**.

### Remaining bench test (extends 9-B2)

1. **Pull-up.** Board powered, PC817 disconnected. Measure the short-circuit current pin 26 → pin 25 with an isolated meter (mA DC). Then R = V_idle / I.
2. **Threshold.** With a low-resistance isolated switch (for example a photo-MOS relay or a battery-referenced transistor) and a series potentiometer, set the low level to 0.5, 2, 4, 6 and 8 V at about 5 Hz, 50 % duty. Record pin 26 vs 25 on an isolated scope (V) and the display.
   - What distinguishes the alternatives: the highest low level that still avoids DOSER ERR (and shows counting) is the threshold.
3. **Minimum width.** At an accepted low level, shorten the low time (20, 5, 1, 0.2 ms) at a fixed rate. The shortest accepted width bounds the input filter.

## 5. Gap 5 — Interface modules

### 5.1 "817 Module" 2-channel PC817 board

**Finding.**
- Codrey Electronics, "Dual PC817 Optocoupler Module – Buy or Do It Yourself?", T.K. Hareendran, updated 2023-03-17, reverse-engineered from the board (a blog, not the maker):
  - Terminals "IN1-G and IN2-G are input connection points" and V1-G / V2-G are the outputs.
  - Input: "a 3KΩ resistor and a red LED in series with the input of the PC817"; measured "circa 1mA" at 5 V input.
  - Output: "**a 3KΩ resistor is wired in series with the collector/output terminal** of the optocoupler … it does not act as a pull-up resistor."
  - Per-channel jumper: when installed "the G pins of input and output are linked up"; removed allows an external ground.
- Otronic product page (seller): "The jumper connects the minus/GND planes for a Common Ground. To achieve full isolation, the jumper should be removed." Input 3.6–24 V, output 3.6–30 V, "PC817X", 150 mW per output.
- Sharp PC817XxNSZ1B datasheet, Sheet No. OP18002EN, p. 1 and p. 4 (manufacturer):
  - CTR 50–400 % at I_F = 5 mA, V_CE = 5 V (I_C 2.5–30 mA).
  - V_CE(sat) 0.1 typ / 0.2 max V at I_F = 20 mA, I_C = 1 mA.
  - t_r 4 / 18 µs, t_f 3 / 18 µs (V_CE = 2 V, I_C = 2 mA, R_L = 100 Ω); f_C 80 kHz.
  - Absolute maximum I_F 50 mA, I_C 50 mA, V_CEO 80 V, isolation 5 kV rms.

**Check against bench records (inference).**
- E14 "302" = 3.0 kΩ and "G IN↔G OUT 0 Ω with jumper, OL without": matches the Codrey topology.
- E15: 5.1 V through 10.93 kΩ to OUT1 predicts V_low = 0.15 + (5.1 − 0.15) × 3.0 / (10.93 + 3.0) ≈ **1.2 V**. 1.2 V was measured, which confirms 3 kΩ in series with the collector.
- E12: the same series resistor limits DOS1's low level to ≥ 11.4 × 3.0 / (R_pu + 3.0), which is about 8.9 V for R_pu ≈ 0.85 kΩ, even with a perfect transistor.
- The input current is also limited. (5 V − ~1.1 V − ~1.8 V red LED) / 3 kΩ ≈ 0.7 mA, so I_C is CTR-limited to roughly 0.35–3 mA.
- Pulling DOS1 to about 1 V with R_pu ≈ 1 kΩ needs about 10–13 mA of sink current. At the 50 % minimum CTR that would need I_F ≈ 20–25 mA, and the 3 kΩ series resistor would also have to be removed.
- Switching speed is not a limit at 18.5 Hz.

**Applicability.** A generic module family; the user's unit is not proven identical. E14/E15 match the Codrey description.

**Confidence.** Medium-high for the topology. The Codrey page is a secondary source, but it agrees with two independent bench readings.

**Conflict.** The Envistia "PC817 Optocoupler Isolation Board User Guide" (dated 2026-03-21) describes a different board: VCC/GND/IN and VCC/GND/OUT terminals, an on-board output pull-up and a jumper that "bridge[s] the on-board pull-up resistor". It warns "Do NOT connect [the grounds] together". It does not apply to the IN/G–V1/G "817 Module".

### 5.2 8-channel 220 V AC optocoupler detector

**Finding (sellers only, lower authority).**
- Output "low level when 220V is present, high level without 220V" (Fruugo listing, from a search snippet).
- "8-channel 220V AC input detection with TTL outputs (3-5V)", supply 3–5 V DC (vxb.com).
- ICStation GY18546: "NPN(Low level) signal output", "DC 3V~24V", AC 110–220 V, no level or timing table.
- ICStation also sells a **PNP high-level-output** 8-channel variant (Tindie, search result), so polarity depends on the exact board.
- No schematic, input threshold, response delay or ripple filtering was found.

**Inference.** An optocoupler AC detector conducts on each half-cycle. Without an RC filter its output can pulse at 50/100 Hz instead of staying low. A detector input draws only a few mA. An unloaded triac output whose RC snubber passes leakage current (E03: inactive outputs 155–166 VAC on a meter, PM about 233 VAC) may light the detector LED and read "on". This could explain E17 (`pm = 1` at idle).

**Confidence.** Low. Bench only.

**Bench test (extends 9-B1, 9-A7).**
- With the Aurelia idle and EV1 forced on (G1 B1), capture SO5 → D22 and SO3 → D26 vs Arduino GND at ≥ 10 kS/s. A steady LOW means filtered; 10/20 ms pulses mean unfiltered.
- Repeat on an idle output with and without a rated dummy load across pin–N. If the output goes HIGH under load, the "on" reading was leakage.
- For threshold: feed one channel from a variac or a series-resistor divider on the mains side, using a rated setup and a qualified person only. Record the VAC rms at which the output changes.

### 5.3 16-channel 5 V low-level-trigger relay board

**Finding (seller documents of the same design family, lower authority).**
- SunFounder "8 Channel 5V Relay Module" (Digi-Key hosted TS0012 datasheet):
  - "LOW Level 5V 8-channel relay interface board, and each channel needs a 15-20mA driver current."
  - "IN1~IN8 … When a low-level signal is input, the Normally Open (NO) contact … connects with the Common (COM)."
  - "Connecting JD-VCC and VCC with a jumper cap indicates that the relay is powered by the main control board's power supply … take the jumper cap off and connect an extra power to JD-VCC … connect VCC to 5V of the MCU board to supply input signals."
- AZ-Delivery "16-Relais Modul Datenblatt", §6 Testing Setup: "When a low level is supplied to signal terminal of the 16-channel relay, the LED at the output terminal will light up." That variant is "12V Powered, 5V Controlled".

**Applicability.** Not the user's exact 16-channel 5 V board. [Doc 20 L31](../aurelia-hil/20_current_wiring_map.md) records the board as "Low Level Trigger: LOW = ON".

**Conflict.** The SunFounder sheet also says "When input is at low level, the relay is off, and the indicator light is on", which contradicts its own pinout text. Treat polarity as verified only by the user's marking and a bench check.

**Implication (inference, with §6).**
- A HIGH-impedance (tri-stated) Mega pin leaves the input LED unpowered, so the relay is **OFF**.
- At 15–20 mA per active channel, many channels driven LOW at once approach the ATmega2560 port-group and 200 mA GND-pin limits (§6). The current design energises only a few at a time.

## 6. Gap 6 — Arduino Uno R3 / Mega 2560 facts

### Findings

- **Auto-reset on port open (Mega 2560).** Retired official Arduino page "ArduinoBoardMega2560", read from a verbatim mirror at download.lulzbot.com:
  - "One of the hardware flow control lines (DTR) of the ATmega8U2 is connected to the reset line … via a 100 nanofarad capacitor. When this line is asserted (taken low), the reset line drops long enough to reset the chip."
  - "When the Mega2560 is connected to either a computer running Mac OS X or Linux, it resets each time a connection is made to it from software (via USB). For the following half-second or so, the bootloader is running."
  - "it will intercept the first few bytes of data sent to the board after a connection is opened."
  - "The Mega2560 contains a trace that can be cut to disable the auto-reset … connecting a 110 ohm resistor from 5V to the reset line."
  - The current Arduino datasheet (A000067, modified 19/11/2026) does not repeat this text.
- **Uno R3.** The official schematic A000066-schematics.pdf has a 100 nF capacitor C5 on the ATmega16U2 DTR → RESET net. This was read from the extracted text labels "DTR", "C5", "100n" and "RESET", not from a visual check.
- **Windows hosts.** The retired page's "Mac OS X or Linux" wording does not exclude Windows. The reset follows whenever the host asserts DTR.
- **Web Serial.** The specification ([WICG Serial](https://wicg.github.io/serial/), source `index.bs`) does not define the DTR state on `open()`; only `setSignals({dataTerminalReady})` asserts or deasserts it. Whether the dashboard's Chrome `open()` resets the Mega is therefore implementation-defined (bench check below).
- **Pin state during reset.**
  - ATmega2560 datasheet 2549Q–AVR–02/2014, §12.1 (PDF p. 57): "The I/O ports of the AVR are immediately reset to their initial state when a reset source goes active. This does not require any clock source to be running." Port pin descriptions: pins "are tri-stated when a reset condition becomes active".
  - The same holds for ATmega328P (7810D–AVR–01/15, §10.1, PDF p. 40).
  - Pins then stay inputs without pull-up through the bootloader until `setup()` runs.
- **`INPUT_PULLUP` resistance.**
  - ATmega2560 §31.1 DC Characteristics, p. 355: R_PU "I/O Pin Pull-up Resistor" **20 min / 50 max kΩ**; R_RST 30–60 kΩ.
  - ATmega328P (automotive 7810D, §28.2, PDF p. 259): R_PU 20–50 kΩ. The retired Arduino Mega page says the same: "internal pull-up resistor (disconnected by default) of 20-50 kOhms".
- **Input thresholds** (V_CC 2.4–5.5 V): V_IL max 0.3 V_CC, V_IH min 0.6 V_CC (ATmega2560 p. 355; ATmega328P p. 258). At 5 V that is 1.5 V and 3.0 V.
- **Per-pin current.**
  - Absolute maximum "DC Current per I/O Pin 40.0 mA; DC Current VCC and GND Pins 200.0 mA" (ATmega2560 §31 p. 355; ATmega328P §28.1 p. 258).
  - ATmega2560 note 3: sinking above the 20 mA test condition is allowed at steady state only if the port-group sums hold. Example: "The sum of all IOL, for ports C0-C7, G0-G1, D0-D7, L0-L7 should not exceed 200mA." Others are ≤ 100–200 mA per group; V_OL is 0.9 V max at 20 mA.
  - The automotive 328P sheet adds "Maximum current per port = ±30 mA" (automotive-specific; the commercial sheet DS40002061 was too large to fetch and was not checked).
  - The retired Arduino page says "Each pin can provide or receive a maximum of 40 mA". Newer Arduino pages use 20 mA as the recommended level.
- **External interrupts.** Arduino Language Reference `attachInterrupt()`, from the `arduino/reference-en` source that renders [docs.arduino.cc](https://docs.arduino.cc/language-reference/en/functions/external-interrupts/attachInterrupt/):
  - "Uno Rev3, Nano, Mini, other 328-based: 2, 3"; "Mega, Mega2560, MegaADK: 2, 3, 18, 19, 20, 21" with "(pins 20 & 21 are not available to use for interrupts while they are used for I2C communication)".
  - Recommended form: `attachInterrupt(digitalPinToInterrupt(pin), ISR, mode)`. Modes: LOW, CHANGE, RISING, FALLING.
  - "Inside the attached function, delay() won't work and the value returned by millis() will not increment … declare as volatile any variables that you modify within the attached function … micros() works initially but will start behaving erratically after 1-2 ms."
  - The Mega page maps "2 (interrupt 0), 3 (interrupt 1), 18 (interrupt 5), 19 (interrupt 4), 20 (interrupt 3), and 21 (interrupt 2)".

### Effect on this HIL (inference, from source)

- [`hil_firmware.ino` L130–151](../../hil_firmware/hil_firmware.ino) writes `RELAY_OFF` (HIGH) before `pinMode(OUTPUT)`, so `setup()` itself causes no LOW glitch.
- During reset and the ~0.5 s bootloader, all relay inputs are tri-stated. **All 16 relays release**: LP, both temperature relays and all buttons open.
- `setup()` then sets **temperature cold ON and LP_FULL OFF** (L142–144).
- So every dashboard connect that resets the Mega briefly opens the NTC path and then presents "cold, LP not full" to the Aurelia until the dashboard re-sends its state. This would start a refill (EVL + PM). It fits E17 (`lp` low, temp cold, `pm = 1` just after reset).

### Applicability

Official Arduino and Microchip documents, for the stated board revisions (Mega 2560 Rev3, Uno R3). The emulator board model is not yet named (E25).

### Confidence

High for the datasheet values, auto-reset and interrupt pins. Web Serial DTR behaviour: unknown.

### Remaining bench test (extends 9-B9)

- **Stimulus.** With the Aurelia off, connect the dashboard (Web Serial) to a running Mega.
- **Record.** D13 LED / D4 (LP relay drive) / D3 / D2 vs Arduino GND on a logic analyser. Also telemetry `t_ms` at the first frame.
- **What distinguishes the alternatives.** A tri-state window (pins float, relays click off) and `t_ms` restarting near 0 means Chrome asserts DTR and the Mega resets. No change means no reset.

## 7. Incidental findings on other §9-A questions

- **9-A9 `BOIL. PROBE V.C.` / `N.C.`** Aurelia II technician temperature display (EN p. 65; IT "la sonda di temperatura non è collegata / è in corto"):
  - "c) "N.C.": the temperature probe is not connected; d) "C.C.": the temperature probe has short circuited."
  - "LOW" = unit below 70 °C.
  - E04's "V.C." is probably a misreading of N.C. or C.C. (inference). E04 is the partial setup before the heat sensor was connected, so "N.C." is the expected text.
  - Applies to the Aurelia II Digit; the Plus wording is not confirmed.
- **9-A10 board identity.** The 2008 parts list names 04900714 the **3/4-group** Plus unit, and the 2-group Plus entry is a malformed "049000713". The 2023 list has "04900714.T … Aurelia Plus 2/3/4 Group w/Timer". A 2-group machine with 04900714 therefore uses a unit that also supports groups 3–4; the board's DIP switch ([doc 15 L676](../aurelia-hil/15_arduino_connection.md)) may select this. **No public source names Gicar as the maker of 04900714**; only Aurelia II Gicar doser boxes appeared in seller results. No public pinout found.
- **9-A5 level rule.** The Plus says 90 s (local L1321). The Aurelia V table (Aurelia II §11, EN p. 77; local §10 L1342; the Aurelia S table at local L1352 repeats it) says "If within 90 sec. from onset, with pump inserted during the levelling, at 180 sec., if the level has not been re-established". The V firmware therefore uses 90 s with pump-during-levelling and 180 s without. Pump-during-levelling is a programmable option on the V ("ACTIVATING LEVELLING PUMP", local L1101–1123). The observed REFILL ERROR at ≈92 s (E07) fits the 90 s branch.

## 8. Suggested additions to the evidence table

Classification follows 01_evidence.md. "public datasheet (seller)" marks lower-authority seller or blog pages. All rows: no run and no measurement point (documentary).

| ID | Source + location | Claim | Applies to | Classification | Confidence |
|---|---|---|---|---|---|
| R01 | Aurelia II handbook (Mar 2012) §6.3 EN p. 56; Wave Digit-T3 p. 21 (P6–P10); Appia Compact Ed. 04 EN p. 29; Appia II Ed. 02 Fig. 19 EN p. 33 | Each group has four dose keys (1/2 short, 1/2 long) and one "continuous coffee" key | Related models; Plus manual consistent (local L1093, L1163) | manufacturer/design intent | high (family) |
| R02 | Local Aurelia manual §7.2 L758–772 (p. 51) vs §7.3 L1086–1093 (p. 55); Aurelia II §7.2 EN p. 60 / IT p. 22 | Programming sample delivery ends with the same coffee key (Aurelia I Vip Plus) or the continuous key (Aurelia I V, Aurelia II T3/Digit) | Plus (local) and related | manufacturer/design intent | high (text); normal-use stop not stated |
| R03 | Local Aurelia manual L1093, L1166; Aurelia II EN p. 68–70; Appia II p. 36 | Holding the first unit's continuous key 5 s enters dose programming; ≥ 8 s (Appia: ≥ 10 s) restores standard doses — V-type firmware | Aurelia V, Appia; Plus unknown | manufacturer/design intent | medium |
| R04 | Local Aurelia manual §7.3 L1170 (p. 56); Aurelia II §7.4 EN p. 70; Appia II §7.5 EN p. 36 | Standard doses 1CN 40 cc, 2CN 60 cc, 1CL 50 cc, 2CL 85 cc; hot water 9 s; steam 0 s (= continuous) | V / Appia; Plus factory value unpublished (local L760–762) | manufacturer/design intent | medium |
| R05 | Parts Town `nuov04900027`; local price list L821–822; 2008 list L332 | 04900027 "Flow Meter FH12" / "Dosatore volumetrico ott."; obsolete, replaced by 04900026 "1/4-1/4 Gas 2.8x0.5 NSF". No K-factor published | Aurelia (I) flowmeter | public datasheet (seller) + manufacturer parts list | high (identity); K absent |
| R06 | Aurelia II handbook §10 IT p. 37 (Errore dosatore / Errore erogazione) | Italian original: delivery not interrupted manually "si arriva al blocco di tempo limite (120 sec.)"; DELIVERY ERROR = 120 s reached without the programmed pulses; display and continuous key flash | Aurelia II Digit; wording identical to Plus English table (local L1319–1320) | manufacturer/design intent | high (intent) |
| R07 | Aurelia II §11 IT p. 39 / EN p. 77; Appia Compact §9 EN p. 48 | DOSER ERROR = no pulses ("non invia impulsi") within the first 3 s of delivery; dispensing key stays lit, continuous key flashes; solution "interrupt the delivery" | Aurelia V, Appia | manufacturer/design intent | high (intent) |
| R08 | Digmesa FHKSC 932-930x/Vxxxx V01 p. 2–5 | Comparable flowmeter: NPN open collector, pull-up required (12 V → 4k7 example), sat < 0.7 V, ≤ 20 mA sink, 3.8–24 V, ~50 % duty, 1250–2382 pulses/L (2-magnet) | Different maker and pressure class — reference only | public datasheet | n/a for 04900714 |
| R09 | Codrey Electronics "Dual PC817 Optocoupler Module", 2023-03-17 | "817 Module": IN–G inputs with 3 kΩ + red LED; 3 kΩ **in series with the collector/output**; per-channel jumper links input G and output G | Generic module family; matches E14/E15 | public datasheet (seller/blog) | medium-high |
| R10 | Otronic 2-ch optocoupler module page | Jumper connects the GND planes (common ground); remove for isolation; in 3.6–24 V, out 3.6–30 V | Same family | public datasheet (seller) | medium |
| R11 | Sharp PC817XxNSZ1B, OP18002EN p. 1, p. 4 | CTR 50–400 % @ I_F 5 mA; V_CE(sat) ≤ 0.2 V @ I_F 20 mA / I_C 1 mA; t_r / t_f ≤ 18 µs; f_C 80 kHz; I_F max 50 mA | PC817 part (rank on module unknown) | public datasheet | high |
| R12 | Fruugo / vxb / ICStation (Tindie) listings | 8-ch 220 V AC detector: output LOW with 220 V present, HIGH absent; TTL 3–5 V; PNP high-level variants also sold | Generic; exact board unverified | public datasheet (seller) | low |
| R13 | SunFounder TS0012 (Digi-Key); AZ-Delivery 16-Relais §6 | Low-level trigger; 15–20 mA input drive per channel; JD-VCC jumper links relay supply to VCC; LOW lights LED / closes NO | Same design family, not exact board | public datasheet (seller) | medium |
| R14 | Retired Arduino Mega2560 page (mirror) "Automatic (Software) Reset"; Uno R3 schematic A000066 (C5 100n) | DTR → 100 nF → RESET; reset on each software connection; bootloader ~0.5 s; intercepts first bytes; cut trace / 110 Ω to disable | Mega 2560 (Rev3), Uno R3 | public datasheet | high |
| R15 | ATmega2560 2549Q §12.1 p. 57, §31 p. 355; ATmega328P 7810D §10.1 p. 40, §28 p. 258–259 | Pins tri-state on reset; R_PU 20–50 kΩ; V_IL ≤ 0.3 V_CC, V_IH ≥ 0.6 V_CC; 40 mA/pin and 200 mA VCC/GND absolute maximum; port-group sums | ATmega2560 / ATmega328P | public datasheet | high |
| R16 | Arduino `attachInterrupt()` reference | Interrupt pins Uno 2, 3; Mega 2, 3, 18, 19, 20, 21 (20/21 not while I2C); ISR rules (millis, delay, volatile) | Uno R3 / Mega 2560 | public datasheet | high |
| R17 | Aurelia II handbook EN p. 65 (IT equivalent) | Temperature display "N.C." = probe not connected, "C.C." = probe short circuit, "LOW" < 70 °C | Aurelia II Digit | manufacturer/design intent | medium (for Plus) |
| R18 | 2008 parts list L306, L332; 2023 price list L867 | 04900714 = "Centr. Aurelia Plus 3/4 GR" (2008); "04900714.T Aurelia Plus 2/3/4 Group w/Timer" (2023) | 04900714 | manufacturer/design intent | high (listing) |

**Inferences recorded here, not as evidence rows.**
- **I-1.** Board DOS1 pull-up ≥ ~0.85 kΩ (§4).
- **I-2.** The PC817 module's 3 kΩ series output resistor sets the 8.9 V floor (E12) and the 1.2 V reading (E15) (§5.1).
- **I-3.** Mega reset releases all relays, then defaults to cold + LP not full (§6).
- **I-4.** Detector leakage or unfiltered ripple may explain idle `pm = 1` (§5.2).
- **I-5.** A key-1 dose is about 50–95 pulses only if comparable K values held (§2).

## 9. Source list

Retrieved 2026-11-27. The 16-hex SHA-256 prefix applies to the downloaded copy.

| Source | URL | Authority | SHA-256 prefix |
|---|---|---|---|
| Nuova Simonelli Aurelia II handbook, versions S/V/Digit/T3, IT/EN/FR, March 2012 (retailer-hosted manufacturer PDF) | https://www.seattlecoffeegear.com/cdn/shop/files/simonelli-aurelia-user-manual.pdf | manufacturer | e4bbfe935a4ea9d9 |
| Nuova Simonelli Aurelia Wave Digit-T3 handbook, IT/EN | https://cdn.shopify.com/s/files/1/0014/0584/5577/files/Aurelia-Wave-Manual-All.pdf | manufacturer | bb9b244ca946169d |
| Nuova Simonelli Appia Compact handbook, Ed. 04 | https://www.seattlecoffeegear.com/cdn/shop/files/simonelli-appia-user-manual.pdf | manufacturer | 12ac03958049325d |
| Nuova Simonelli Appia II handbook, Ed. 02 | https://cdn.shopify.com/s/files/1/0671/0667/files/manual-appiaii-1.pdf | manufacturer | bffa4cbd85786c28 |
| Parts Town 04900027 "Flow Meter, Fh12" | https://www.partstown.com/nuova-simonelli-usa/nuov04900027 | seller | — |
| Espresso Parts "Gicar 1/4 standard flowmeter" (search snippet only; HTTP 429) | https://www.espressoparts.com/products/gicar-1-4-standard-flowmeter | seller | — |
| Digmesa FHKSC 932-930x/Vxxxx datasheet, Version 01 | https://www.daitron.com/documents/932-930x_Vxxxx_GB_24V_V01.pdf | manufacturer (other make) | 56733c56105e8a32 |
| Sharp PC817XxNSZ1B datasheet, OP18002EN | https://global.sharp/products/device/lineup/data/pdf/datasheet/PC817XxNSZ1B_e.pdf | manufacturer | 04c5dfe12e114068 |
| Codrey Electronics, "Dual PC817 Optocoupler Module", 2023-03-17 | https://www.codrey.com/electronics/dual-pc817-optocoupler-module/ | blog (reverse-engineered) | — |
| Otronic 2-channel optocoupler isolation module | https://www.otronic.nl/en/2-channel-optocoupler-isolation-module.html | seller | — |
| Envistia PC817 isolation board user guide, 2026-03-21 (different board) | https://envistiamall.com/blogs/learn/pc817-optocoupler-isolation-board-voltage-converter-module-user-guide | seller | — |
| ICStation 8-ch optocoupler module (NPN) | https://www.tindie.com/products/icstation/8-channel-optocoupler-isolation-module_gy18546/ | seller | — |
| ICStation 8-ch (PNP variant, search result only) | https://www.tindie.com/products/icstation/ac-110v-220v-8bit-pnp-optocoupler-isolation-module/ | seller | — |
| vxb 8-ch 220 V AC optocoupler board | https://vxb.com/products/8-channel-optocoupler-isolation-board-for-220v-ac | seller | — |
| Fruugo 8-ch detector listing (search snippet only) | https://www.fruugo.ca/8-channel-optocoupler-isolation-board-plc-voltage-detection-module-220v-ac-for-diy/p-414589462 | seller | — |
| SunFounder 8 Channel 5V Relay Module (TS0012) | https://mm.digikey.com/Volume0/opasdata/d220001/medias/docus/2522/TS0012%20DATASHEET.pdf | seller | 6a07253095d39188 |
| AZ-Delivery 16-Relais Modul Datenblatt | https://cdn.shopify.com/s/files/1/1509/1638/files/16-Relais_Modul_Datenblatt_AZ-Delivery_Vertriebs_GmbH_012e386d-2f43-4a93-807e-e63137d51cd7.pdf | seller | 4980c2524a632979 |
| Retired Arduino "ArduinoBoardMega2560" page (verbatim mirror) | https://download.lulzbot.com/AO-100/hardware/electronics/ArduinoMEGA_2560/ArduinoBoardMega2560.html | official (mirror) | — |
| Arduino Mega 2560 Rev3 datasheet A000067 (modified 19/11/2026; no reset text) | https://docs.arduino.cc/resources/datasheets/A000067-datasheet.pdf | official | 3d284a09c2b00285 |
| Arduino UNO Rev3 schematic A000066 | https://docs.arduino.cc/resources/schematics/A000066-schematics.pdf | official | 2c10412003524853 |
| Arduino `attachInterrupt()` reference (source) | https://raw.githubusercontent.com/arduino/reference-en/master/Language/Functions/External%20Interrupts/attachInterrupt.adoc | official | — |
| Microchip ATmega640/1280/1281/2560/2561 datasheet 2549Q–AVR–02/2014 | https://ww1.microchip.com/downloads/en/DeviceDoc/Atmel-2549-8-bit-AVR-Microcontroller-ATmega640-1280-1281-2560-2561_datasheet.pdf | manufacturer | 89db28704377bf06 |
| Microchip ATmega328P (automotive) datasheet 7810D–AVR–01/15 | https://ww1.microchip.com/downloads/en/DeviceDoc/Atmel-7810-Automotive-Microcontrollers-ATmega328P_Datasheet.pdf | manufacturer | fb84858d0b12c695 |
| WICG Web Serial API (source `index.bs`) | https://raw.githubusercontent.com/WICG/serial/main/index.bs | specification | — |

**Unreachable (not used as evidence).**
- manualslib.com/.de/.fr/.mx, manualmachine.com, home-barista.com, gev-online.com, coffeeparts.com.au and robu.in: HTTP 403.
- espressoparts.com: HTTP 429.
- web.archive.org: tool restriction.
- Microchip commercial ATmega328P datasheet: too large or redirected (HTTP 403).
- Musica manual host: connection refused.

A Nuova Simonelli technical/service manual for the Aurelia (I) Plus, and any Gicar datasheet, remain the missing primary sources.

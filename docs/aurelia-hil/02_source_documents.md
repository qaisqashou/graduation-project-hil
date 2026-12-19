# Source Documents

## PDF Inventory

| PDF | Main Use In Project | Reliability For HIL |
|---|---|---|
| [nuova-simonelli-aurelia-mcd-71691.pdf](../references/manuals/nuova-simonelli-aurelia-mcd-71691.pdf) | MCD 09-2019 spare-parts book, major part codes, 2GR/3GR model distinctions. | High for part names and part numbers; low for PCB pinout. |
| [aurelia electrical.pdf](../references/manuals/aurelia%20electrical.pdf) | Electrical symbol legend for Aurelia S, Plus, and V diagrams. | High for signal code meanings; medium for exact project model because it is family-level. |
| [Aurelia User Manual.pdf](../references/manuals/Aurelia%20User%20Manual.pdf) | Operation, programming, boiler fill, pressure/pump adjustment, machine function messages. | High for behavior and alarm logic; not enough for connector pinout. |
| [Aurelia User Manual (other one).pdf](../references/manuals/Aurelia%20User%20Manual%20%28other%20one%29.pdf) | Duplicate copy of the user manual. | Same as main user manual; useful backup only. |
| [Aurelia 2 group Spec Sheet.pdf](../references/manuals/Aurelia%202%20group%20Spec%20Sheet.pdf) | Site requirements, power, water, size, weight. | High for installation specs. |
| [Aurelia 2008-02-12.pdf](../references/manuals/Aurelia%202008-02-12.pdf) | Older Aurelia spare-parts book and selected `04900714` board-family evidence. | High for the `04900714` part identity; low for PCB pinout. |
| [732676111-Simonelli-Group-Part-Price-List-2023.pdf](../references/manuals/732676111-Simonelli-Group-Part-Price-List-2023.pdf) | Broad price list with many Simonelli parts, including related board variants. | Medium for cross-checking part codes; noisy because it covers many machines and includes related variants such as `.T`. |

## Important Facts Extracted

| Fact | Source |
|---|---|
| MCD parts book version is 09-2019. | MCD spare-parts book title page. |
| MCD tabs include cabinet, control panel, pouring unit, hydraulic, steam/hot water valves, mixer, boiler, frame, and electrical/electronic parts. | MCD spare-parts book index. |
| User-selected board code is `04900714`; screenshot also shows supplier/catalog code `8NS00714`, 230VAC 50/60Hz, and original code `04900714`. | User-provided screenshot. |
| `04900714` appears in the older Aurelia parts book as `CENTR. AURELIA PLUS 3/4 GR` / `MAIN ELECTRONIC UNIT AURELIA PLUS`. | Aurelia 2008 spare-parts book. |
| `04900814` appears in the MCD parts book as `ELECTRONIC CONTROL UNIT DIGIT PLUS 3-4 GR`; this is now comparison evidence, not the selected board. | MCD electrical/electronic parts list. |
| `04000382` appears as base wiring system Aurelia 09 Plus 2GR. | MCD electrical/electronic parts list. |
| `01300005` is listed as volumetric pump 100 Lt/h for Aurelia 2. | MCD hydraulic parts list. |
| `04900027` is listed as flowmeter. | MCD electrical/electronic parts list. |
| `14100031` is listed as heating element 4500 W for Aurelia 2. | MCD electrical/electronic parts list. |
| Electrical diagrams define `MS`, `R`, `P`, `PM`, `HE`, `TE`, `LP`, `EV1`, `EV2`, `EV3`, `EV4`, `EVHW`, `EVC`, and `EVL`; Plus/V diagrams also include `TP`. | Aurelia electrical PDF. |
| User manual says brewing activates the unit pump and opens the unit solenoid valve. | Aurelia user manual, coffee-making section. |
| User manual defines doser, level, pressure, delivery, grinding, and overcurrent messages. | Aurelia user manual, machine function messages section. |

## Source Limitations

| Missing Detail | Why The PDFs Do Not Solve It |
|---|---|
| Exact PCB connector names and pin numbers | Parts books list part codes, not PCB pinout. |
| Exact board test points | Electrical diagrams are machine wiring diagrams, not PCB service schematics. |
| Whether the physical board is exactly `04900714` or a variant such as `04900714.T` | Resolved from user-provided board sticker photos dated 2026-08-26: the physical board label shows `04900714` without `.T`; see the [selected pinout](20_current_wiring_map.md) and [recorded measurements](11_data_collection_checklists.md) for bench evidence. |
| Voltage levels at safe measurement points | Must be measured on the actual board with proper isolation and tools. |
| Flowmeter pulse voltage and frequency | The PDFs identify flowmeter parts, but not the live signal format. |
| Level probe electrical behavior | The PDFs identify the level probe and level system, but not enough for a safe simulation circuit. |
| Pressure feedback type | MCD list includes `09200018 PRESSURE TRANSDUCER R1 WITHOUT LEAD`, while electrical diagrams also use pressostat symbol `P`; physical verification is required. |

## How To Cite Sources In Project Work

Use a simple source note for every table row that affects hardware or troubleshooting:

| Source Type | Citation Example |
|---|---|
| PDF fact | `Source: MCD 09-2019 spare-parts book, electrical/electronic parts list.` |
| Manual behavior | `Source: Aurelia user manual, machine function messages.` |
| Measured fact | `Source: Measured on board 04900714, date, tool, test condition.` |
| Team assumption | `Source: Project assumption, needs validation.` |

Do not mark a hardware fact as confirmed until it has either a clear PDF source that exactly matches the target machine or a physical measurement/photo.


> Project: **ECB-HIL-AI: AI-Assisted HIL Testing for Electronic Control Boards**

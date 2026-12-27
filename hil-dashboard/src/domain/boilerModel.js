/**
 * Virtual boiler: temperature -> pressure -> pressure switch -> Heater Demand.
 *
 * Everything here is SIMULATED. The caller says what is drawing heat (hot water and Group 1 from the
 * board valves, steam from the on-screen levers). Nothing is sent to the Aurelia, and Heater Demand
 * never switches a real heater. On the machine the pressure switch sits in the heater supply and is
 * not a board input, so a bench without a pressurised boiler has nothing real to read.
 */

export const BOILER_AMBIENT_C = 20;

// Pressure-switch limits (gauge bar). The Aurelia manual (section 5.2, p. 44) advises 1 - 1.4 bar.
// The exact on/off points are chosen here; replace them with gauge readings from the machine.
export const HEATER_ON_BELOW_BAR = 1.0;
export const HEATER_OFF_AT_BAR = 1.2;

// The Aurelia shows MACHINE READY at 110 C. Here the dashboard switches the sensor relay to Hot.
export const READY_TEMP_C = 110;

// Cooling rates are chosen for the simulation, not measured. They add up when used together.
const COOLING_C_PER_SEC = 0.05;          // idle heat loss while the heater is off
const HOT_WATER_COOLING_C_PER_SEC = 0.5; // hot-water draw replaced by cold refill
const STEAM_COOLING_C_PER_SEC = 0.4;     // each open steam lever
const BREW_COOLING_C_PER_SEC = 0.1;      // Group 1 delivery: heats the brew water, draws none from the boiler

/** Gauge pressure (bar) of saturated steam at tempC (Antoine equation). 0 up to about 100 C. */
export function boilerPressureBar(tempC) {
  const absoluteMmHg = 10 ** (8.14019 - 1810.94 / (244.485 + tempC));
  return Math.max(absoluteMmHg / 750.062 - 1.01325, 0);
}

/** Pressure switch with a gap between its limits, so the heater does not flick on and off. */
export function nextHeaterDemand(previous, pressureBar) {
  if (pressureBar < HEATER_ON_BELOW_BAR) return true;
  if (pressureBar >= HEATER_OFF_AT_BAR) return false;
  return previous;
}

/** The pressure-switch card and Heater Demand always come from the same decision. */
export function pressureSwitchFor(heaterDemand, faultMode) {
  if (!heaterDemand) return 'ok';
  return faultMode === 'heater_no_rise' ? 'heater_no_rise' : 'heating_demand';
}

/** Cold boiler: no pressure, so the switch calls for heat. */
export const COLD_BOILER = {
  boilerTempC: BOILER_AMBIENT_C,
  boilerPressureBar: 0,
  heaterDemand: true,
  pressureSwitchState: 'heating_demand',
};

/**
 * Advance the virtual boiler by one second.
 * load: { hotWater, brewing, steamLevers } - what is drawing heat now (steamLevers = number open).
 */
export function stepBoiler({ boilerTempC, heaterDemand, heatingSpeedCPerSec, faultMode }, load = {}) {
  const { hotWater = false, brewing = false, steamLevers = 0 } = load;
  let tempC = boilerTempC;
  if (!heaterDemand) {
    tempC -= COOLING_C_PER_SEC;
  } else if (faultMode !== 'heater_no_rise') {
    tempC += heatingSpeedCPerSec;
  }
  if (hotWater) tempC -= HOT_WATER_COOLING_C_PER_SEC;
  if (brewing) tempC -= BREW_COOLING_C_PER_SEC;
  // Without pressure no steam leaves the boiler, so an open lever takes no heat.
  if (boilerPressureBar(boilerTempC) > 0) tempC -= steamLevers * STEAM_COOLING_C_PER_SEC;
  // Keep two decimals: rounding to 0.1 would cancel the 0.05 C cooling step.
  tempC = Math.round(Math.max(tempC, BOILER_AMBIENT_C) * 100) / 100;

  const pressureBar = boilerPressureBar(tempC);
  const demand = nextHeaterDemand(heaterDemand, pressureBar);
  return {
    boilerTempC: tempC,
    boilerPressureBar: Math.round(pressureBar * 100) / 100,
    heaterDemand: demand,
    pressureSwitchState: pressureSwitchFor(demand, faultMode),
  };
}

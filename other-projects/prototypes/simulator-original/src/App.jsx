import React, { useEffect, useMemo, useState } from 'react';
import {
  CirclePower,
  Droplets,
  Flame,
  Gauge,
  Play,
  RotateCcw,
  Settings,
  Square,
  TimerReset,
  Waves
} from 'lucide-react';

const GROUP_PROGRAMS = [
  { name: 'Single', ml: 30, icon: '1', color: 'red' },
  { name: 'Double', ml: 60, icon: '2', color: 'green' },
  { name: 'Long', ml: 90, icon: 'L', color: 'tan' },
  { name: 'Manual', ml: null, icon: 'M', color: 'blue' },
  { name: 'Stop', ml: 0, icon: 'S', color: 'white' }
];

const UTILITY_BUTTONS = [
  { label: 'Power', icon: <CirclePower size={13} /> },
  { label: 'Fill boiler', icon: <Droplets size={13} /> },
  { label: 'Heating', icon: <Flame size={13} /> },
  { label: 'Settings', icon: <Settings size={13} /> }
];

const MACHINE_HOTSPOTS = {
  utility: [
    { x: 44.9, y: 23.4, w: 2.5, h: 4.3 },
    { x: 47.7, y: 23.4, w: 2.5, h: 4.3 },
    { x: 50.4, y: 23.4, w: 2.5, h: 4.3 },
    { x: 53.1, y: 23.4, w: 2.5, h: 4.3 }
  ],
  g1: [
    { x: 25.6, y: 21.8, w: 3.4, h: 6.2 },
    { x: 28.9, y: 21.8, w: 3.4, h: 6.2 },
    { x: 32.1, y: 21.8, w: 3.4, h: 6.2 },
    { x: 35.3, y: 21.8, w: 3.4, h: 6.2 },
    { x: 38.6, y: 21.8, w: 3.4, h: 6.2 }
  ],
  g2: [
    { x: 60.9, y: 21.8, w: 3.4, h: 6.2 },
    { x: 64.1, y: 21.8, w: 3.4, h: 6.2 },
    { x: 67.3, y: 21.8, w: 3.4, h: 6.2 },
    { x: 70.5, y: 21.8, w: 3.4, h: 6.2 },
    { x: 73.8, y: 21.8, w: 3.4, h: 6.2 }
  ]
};

const initialGroup = {
  active: false,
  program: null,
  targetMl: 0,
  flowMl: 0,
  seconds: 0,
  solenoid: false
};

function formatTime(seconds) {
  const whole = Math.floor(seconds);
  const mins = String(Math.floor(whole / 60)).padStart(2, '0');
  const secs = String(whole % 60).padStart(2, '0');
  return `${mins}:${secs}`;
}

function App() {
  const [power, setPower] = useState(true);
  const [heating, setHeating] = useState(true);
  const [settingsOpen, setSettingsOpen] = useState(false);
  const [temperature, setTemperature] = useState(91.2);
  const [waterLevel, setWaterLevel] = useState(86);
  const [g1, setG1] = useState(initialGroup);
  const [g2, setG2] = useState(initialGroup);
  const [lastAction, setLastAction] = useState('Machine ready');

  const pump = power && (g1.active || g2.active);
  const activeCount = Number(g1.active) + Number(g2.active);

  const machineStatus = useMemo(() => {
    if (!power) return 'OFF';
    if (g1.active && g2.active) return 'BREWING G1 + G2';
    if (g1.active) return 'BREWING GROUP 1';
    if (g2.active) return 'BREWING GROUP 2';
    if (temperature < 89.5 && heating) return 'HEATING';
    return 'READY';
  }, [power, g1.active, g2.active, temperature, heating]);

  useEffect(() => {
    const timer = setInterval(() => {
      if (!power) return;

      setTemperature((t) => {
        let next = t;
        if (activeCount > 0) next -= 0.035 * activeCount;
        if (heating && next < 92.0) next += 0.055;
        if (!heating && activeCount === 0 && next > 24) next -= 0.008;
        return Math.max(24, Math.min(94, next));
      });

      const tickGroup = (group, setter, name) => {
        if (!group.active) return;
        setter((prev) => {
          if (!prev.active) return prev;
          const nextFlow = prev.flowMl + 1.7;
          const nextSeconds = prev.seconds + 0.1;
          const reachedTarget = prev.targetMl !== null && prev.targetMl > 0 && nextFlow >= prev.targetMl;
          if (reachedTarget) {
            setLastAction(`${name} finished ${prev.program} - ${Math.round(prev.targetMl)} ml`);
            return {
              ...prev,
              active: false,
              flowMl: prev.targetMl,
              seconds: nextSeconds,
              solenoid: false
            };
          }
          return { ...prev, flowMl: nextFlow, seconds: nextSeconds };
        });
      };

      tickGroup(g1, setG1, 'Group 1');
      tickGroup(g2, setG2, 'Group 2');

      if (pump) {
        setWaterLevel((level) => Math.max(12, level - 0.018 * Math.max(1, activeCount)));
      } else if (waterLevel < 84) {
        setWaterLevel((level) => Math.min(86, level + 0.10));
      }
    }, 100);

    return () => clearInterval(timer);
  }, [power, heating, pump, activeCount, g1.active, g2.active, waterLevel]);

  const stopGroup = (which) => {
    const setter = which === 'g1' ? setG1 : setG2;
    const current = which === 'g1' ? g1 : g2;
    setter({ ...current, active: false, solenoid: false });
    setLastAction(`${which === 'g1' ? 'Group 1' : 'Group 2'} stopped`);
  };

  const startGroup = (which, programIndex) => {
    if (!power) {
      setLastAction('Turn the machine on first');
      return;
    }
    if (programIndex === 4) {
      stopGroup(which);
      return;
    }

    const program = GROUP_PROGRAMS[programIndex];
    const setter = which === 'g1' ? setG1 : setG2;
    setter({
      active: true,
      program: program.name,
      targetMl: program.ml,
      flowMl: 0,
      seconds: 0,
      solenoid: true
    });
    setLastAction(`${which === 'g1' ? 'Group 1' : 'Group 2'} started ${program.name}`);
  };

  const handleUtility = (index) => {
    if (index === 0) {
      setPower((p) => {
        const next = !p;
        if (!next) {
          setG1(initialGroup);
          setG2(initialGroup);
          setLastAction('Machine powered off');
        } else {
          setLastAction('Machine powered on');
        }
        return next;
      });
    }
    if (index === 1) {
      if (!power) return setLastAction('Turn the machine on first');
      setWaterLevel(100);
      setLastAction('Boiler fill command - level set to 100%');
    }
    if (index === 2) {
      if (!power) return setLastAction('Turn the machine on first');
      setHeating((h) => !h);
      setLastAction(`Heating ${heating ? 'disabled' : 'enabled'}`);
    }
    if (index === 3) {
      if (!power) return setLastAction('Turn the machine on first');
      setSettingsOpen((s) => !s);
      setLastAction('Settings panel toggled');
    }
  };

  const resetSimulation = () => {
    setPower(true);
    setHeating(true);
    setTemperature(91.2);
    setWaterLevel(86);
    setG1(initialGroup);
    setG2(initialGroup);
    setLastAction('Simulation reset');
  };

  return (
    <main className="app-shell">
      <section className="hero">
        <div>
          <p className="eyebrow">Nuova Simonelli Aurelia simulator prototype</p>
          <h1>ECB-HIL-AI</h1>
          <p className="subtitle">
            AI-Assisted HIL Testing for Electronic Control Boards.
            An espresso machine model with clickable controls, simulated brew timing,
            water flow, pump state, group solenoids, boiler temperature and water level.
          </p>
        </div>
        <button className="reset-button" onClick={resetSimulation}>
          <RotateCcw size={17} /> Reset
        </button>
      </section>

      <section className="machine-card">
        <DrawnMachine
          power={power}
          heating={heating}
          pump={pump}
          machineStatus={machineStatus}
          temperature={temperature}
          waterLevel={waterLevel}
          g1={g1}
          g2={g2}
          onUtility={handleUtility}
          onBrew={startGroup}
        />

        <div className="machine-toolbar">
          <span className={`power-pill ${power ? 'on' : ''}`}>{power ? 'POWER ON' : 'POWER OFF'}</span>
          <span className="last-action">{lastAction}</span>
        </div>
      </section>

      <section className="dashboard-grid">
        <StatusCard
          title="Machine"
          icon={<Gauge size={18} />}
          items={[
            ['Status', machineStatus],
            ['Pump', pump ? 'ON' : 'OFF'],
            ['Temperature', power ? `${temperature.toFixed(1)} C` : '--'],
            ['Heating', power && heating ? 'ON' : 'OFF'],
            ['Water level', power ? `${waterLevel.toFixed(0)}%` : '--']
          ]}
        />

        <GroupCard name="Group 1" group={g1} onStop={() => stopGroup('g1')} />
        <GroupCard name="Group 2" group={g2} onStop={() => stopGroup('g2')} />
      </section>

      <section className="control-panel">
        <div className="panel-heading">
          <div>
            <p className="eyebrow">Backup controls</p>
            <h2>Clickable control panel</h2>
          </div>
          <span className={`power-pill ${power ? 'on' : ''}`}>{power ? 'POWER ON' : 'POWER OFF'}</span>
        </div>

        <div className="control-columns">
          <div className="utility-grid">
            <ControlButton icon={<CirclePower />} label="Power" onClick={() => handleUtility(0)} active={power} />
            <ControlButton icon={<Droplets />} label="Fill boiler" onClick={() => handleUtility(1)} />
            <ControlButton icon={<Flame />} label="Heating" onClick={() => handleUtility(2)} active={heating && power} />
            <ControlButton icon={<Settings />} label="Settings" onClick={() => handleUtility(3)} active={settingsOpen} />
          </div>

          <BrewControls title="Group 1" onPress={(i) => startGroup('g1', i)} group={g1} disabled={!power} />
          <BrewControls title="Group 2" onPress={(i) => startGroup('g2', i)} group={g2} disabled={!power} />
        </div>
      </section>

      {settingsOpen && (
        <section className="settings-card">
          <div>
            <p className="eyebrow">Simulation settings</p>
            <h2>Machine behavior</h2>
          </div>
          <div className="settings-grid">
            <label>
              Boiler target
              <input
                type="range"
                min="88"
                max="94"
                step="0.5"
                value={Math.max(88, Math.min(94, temperature))}
                onChange={(e) => setTemperature(Number(e.target.value))}
              />
              <span>{temperature.toFixed(1)} C</span>
            </label>
            <div className="settings-note">
              <Waves size={20} />
              Manual brew keeps running until you press the fifth button, Stop, on that group.
            </div>
          </div>
        </section>
      )}

      <footer>
        Prototype behavior only. The machine is an original CSS/React reconstruction inspired by
        the reference shape, not the source photo.
      </footer>
    </main>
  );
}

function DrawnMachine({
  power,
  heating,
  pump,
  machineStatus,
  temperature,
  waterLevel,
  g1,
  g2,
  onUtility,
  onBrew
}) {
  const utilityLabels = ['Power', 'Boiler fill', 'Heating', 'Settings'];

  return (
    <div className={`machine-stage machine-image-stage ${power ? '' : 'machine-off'}`}>
      <div className="machine-render-wrap">
        <img
          src="/machine-render.png"
          alt="Original rendered two-group espresso machine"
          className="rendered-machine"
          draggable="false"
        />

        <div className={`live-machine-screen ${power ? '' : 'off'}`}>
          <span>{machineStatus}</span>
          <strong>{power ? `${temperature.toFixed(1)} C` : '--.- C'}</strong>
        </div>

        <div className="water-indicator" style={{ '--level': `${power ? waterLevel : 0}%` }} />

        {g1.active && <BrewStream left="34.8%" />}
        {g2.active && <BrewStream left="69.8%" />}

        {MACHINE_HOTSPOTS.utility.map((spot, index) => (
          <MachineHotspot
            key={utilityLabels[index]}
            spot={spot}
            label={utilityLabels[index]}
            active={(index === 0 && power) || (index === 2 && heating && power)}
            onClick={() => onUtility(index)}
          />
        ))}

        {MACHINE_HOTSPOTS.g1.map((spot, index) => (
          <MachineHotspot
            key={`g1-${GROUP_PROGRAMS[index].name}`}
            spot={spot}
            label={`Group 1 ${GROUP_PROGRAMS[index].name}`}
            active={g1.active && g1.program === GROUP_PROGRAMS[index].name}
            onClick={() => onBrew('g1', index)}
          />
        ))}

        {MACHINE_HOTSPOTS.g2.map((spot, index) => (
          <MachineHotspot
            key={`g2-${GROUP_PROGRAMS[index].name}`}
            spot={spot}
            label={`Group 2 ${GROUP_PROGRAMS[index].name}`}
            active={g2.active && g2.program === GROUP_PROGRAMS[index].name}
            onClick={() => onBrew('g2', index)}
          />
        ))}
      </div>
    </div>
  );
}

function MachineHotspot({ spot, label, active, onClick }) {
  return (
    <button
      className={`machine-hotspot ${active ? 'active' : ''}`}
      style={{
        left: `${spot.x}%`,
        top: `${spot.y}%`,
        width: `${spot.w}%`,
        height: `${spot.h}%`
      }}
      title={label}
      aria-label={label}
      onClick={onClick}
    />
  );
}

function BrewStream({ left }) {
  return (
    <div className="render-brew-stream" style={{ left }}>
      <span />
      <span />
    </div>
  );
}

function UtilityKeypad({ power, heating, onUtility }) {
  return (
    <div className="utility-keypad">
      {UTILITY_BUTTONS.map((button, index) => (
        <button
          key={button.label}
          className={`${index === 0 && power ? 'active' : ''} ${index === 2 && heating && power ? 'warm' : ''}`}
          title={button.label}
          aria-label={button.label}
          onClick={() => onUtility(index)}
        >
          {button.icon}
        </button>
      ))}
    </div>
  );
}

function GroupHead({ side, group, onPress }) {
  return (
    <div className={`group-unit ${side} ${group.active ? 'brewing' : ''}`}>
      <div className="group-buttons">
        {GROUP_PROGRAMS.map((program, index) => (
          <button
            key={program.name}
            className={`machine-dose ${program.color} ${group.active && group.program === program.name ? 'active' : ''}`}
            title={program.name}
            aria-label={`${side === 'left' ? 'Group 1' : 'Group 2'} ${program.name}`}
            onClick={() => onPress(index)}
          >
            <span>{index === 4 ? <Square size={11} /> : program.icon}</span>
          </button>
        ))}
      </div>
      <div className="group-block">
        <div className="warning-triangle" />
        <div className="chrome-bell">
          <span className="spout left" />
          <span className="spout right" />
        </div>
        <div className="portafilter">
          <span className="basket" />
          <span className="handle" />
        </div>
        {group.active && (
          <div className="coffee-flow">
            <span />
            <span />
          </div>
        )}
      </div>
    </div>
  );
}

function SteamAssembly({ side, active }) {
  return (
    <div className={`steam-assembly ${side} ${active ? 'active' : ''}`}>
      <span className="steam-valve" />
      <span className="steam-arm" />
      <span className="steam-tip" />
    </div>
  );
}

function GaugeCluster({ waterLevel, temperature, power }) {
  const tempRotation = power ? Math.min(128, Math.max(-115, (temperature - 82) * 12 - 80)) : -115;
  const levelHeight = power ? waterLevel : 0;

  return (
    <div className="gauge-cluster">
      <div className="round-gauge small">
        <span className="needle" style={{ transform: `rotate(${tempRotation}deg)` }} />
      </div>
      <div className="round-gauge large">
        <span className="needle" style={{ transform: `rotate(${tempRotation * 0.72}deg)` }} />
      </div>
      <div className="sight-glass">
        <span style={{ height: `${levelHeight}%` }} />
      </div>
    </div>
  );
}

function InfoPlate() {
  return (
    <div className="info-plate">
      <div className="info-title">AURELIA</div>
      <div className="feature-bars">
        <span>Traditional espresso</span>
        <span>Personalized beverages</span>
        <span>Digital intelligence</span>
      </div>
      <p>Two group volumetric espresso simulator with live boiler and brew feedback.</p>
    </div>
  );
}

function StatusCard({ title, icon, items }) {
  return (
    <article className="status-card">
      <div className="card-title">{icon}<h3>{title}</h3></div>
      <div className="stat-list">
        {items.map(([label, value]) => (
          <div className="stat-row" key={label}>
            <span>{label}</span><strong>{value}</strong>
          </div>
        ))}
      </div>
    </article>
  );
}

function GroupCard({ name, group, onStop }) {
  return (
    <article className={`status-card group-card ${group.active ? 'brewing' : ''}`}>
      <div className="card-title"><TimerReset size={18} /><h3>{name}</h3></div>
      <div className="big-readout">{formatTime(group.seconds)}</div>
      <div className="meter">
        <span style={{ width: `${Math.min(100, group.targetMl ? (group.flowMl / group.targetMl) * 100 : group.active ? 70 : 0)}%` }} />
      </div>
      <div className="stat-list compact">
        <div className="stat-row"><span>Program</span><strong>{group.program || '--'}</strong></div>
        <div className="stat-row"><span>Flow</span><strong>{group.flowMl.toFixed(0)} ml</strong></div>
        <div className="stat-row"><span>Solenoid</span><strong>{group.solenoid ? 'OPEN' : 'CLOSED'}</strong></div>
      </div>
      <button className="stop-button" onClick={onStop} disabled={!group.active}><Square size={14} /> Stop</button>
    </article>
  );
}

function ControlButton({ icon, label, onClick, active }) {
  return (
    <button className={`control-button ${active ? 'active' : ''}`} onClick={onClick}>
      {React.cloneElement(icon, { size: 20 })}
      <span>{label}</span>
    </button>
  );
}

function BrewControls({ title, onPress, group, disabled }) {
  return (
    <div className="brew-control-block">
      <div className="brew-title"><span>{title}</span><small>{group.active ? 'BREWING' : 'READY'}</small></div>
      <div className="brew-buttons">
        {GROUP_PROGRAMS.map((program, index) => (
          <button
            key={program.name}
            disabled={disabled}
            className={`${group.active && group.program === program.name ? 'active' : ''} ${index === 4 ? 'danger' : ''}`}
            onClick={() => onPress(index)}
            title={program.name}
          >
            {index === 4 ? <Square size={15} /> : index === 3 ? <Play size={15} /> : program.icon}
          </button>
        ))}
      </div>
      <div className="brew-labels">
        <span>30 ml</span><span>60 ml</span><span>90 ml</span><span>Manual</span><span>Stop</span>
      </div>
    </div>
  );
}

export default App;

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

const DOSE_FILLS = {
  red: ['#e8483c', '#a41f18'],
  green: ['#3bb273', '#0f6b3a'],
  tan: ['#e8caa4', '#b98a55'],
  blue: ['#5b9bdb', '#1c4f8f'],
  white: ['#fbfcfd', '#c3cbd1']
};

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
  return (
    <div className={`machine-stage ${power ? '' : 'machine-off'}`}>
      <svg className="machine-svg" viewBox="0 0 1000 900" xmlns="http://www.w3.org/2000/svg">
        <defs>
          <linearGradient id="silverBody" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0" stopColor="#f3f5f6" />
            <stop offset=".28" stopColor="#d9dfe2" />
            <stop offset=".55" stopColor="#bcc4c9" />
            <stop offset=".8" stopColor="#eaedef" />
            <stop offset="1" stopColor="#c2c9cd" />
          </linearGradient>
          <linearGradient id="chromeBar" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0" stopColor="#ffffff" />
            <stop offset=".5" stopColor="#8b949b" />
            <stop offset="1" stopColor="#eef1f2" />
          </linearGradient>
          <linearGradient id="chromeEar" x1="0" y1="0" x2="1" y2="0">
            <stop offset="0" stopColor="#7c8992" />
            <stop offset=".45" stopColor="#e4eaec" />
            <stop offset="1" stopColor="#6c7a83" />
          </linearGradient>
          <linearGradient id="blackFascia" x1="0" y1="0" x2="1" y2="0">
            <stop offset="0" stopColor="#131619" />
            <stop offset=".46" stopColor="#2d3237" />
            <stop offset=".5" stopColor="#0c0e11" />
            <stop offset="1" stopColor="#14181c" />
          </linearGradient>
          <radialGradient id="bellChrome" cx=".42" cy=".26" r=".85">
            <stop offset="0" stopColor="#ffffff" />
            <stop offset=".38" stopColor="#9aa3aa" />
            <stop offset=".55" stopColor="#15181b" />
            <stop offset=".74" stopColor="#eef1f2" />
            <stop offset="1" stopColor="#69737b" />
          </radialGradient>
          <linearGradient id="portafilterHandle" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0" stopColor="#2b3036" />
            <stop offset=".55" stopColor="#0a0b0d" />
            <stop offset="1" stopColor="#34393f" />
          </linearGradient>
          <radialGradient id="basketChrome" cx=".4" cy=".35" r=".75">
            <stop offset="0" stopColor="#e9edf0" />
            <stop offset=".55" stopColor="#333a41" />
            <stop offset="1" stopColor="#0a0b0d" />
          </radialGradient>
          <linearGradient id="steamRod" x1="0" y1="0" x2="1" y2="1">
            <stop offset="0" stopColor="#3a4048" />
            <stop offset=".5" stopColor="#e8ecee" />
            <stop offset="1" stopColor="#22262b" />
          </linearGradient>
          <linearGradient id="gaugeFace" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0" stopColor="#fdfefe" />
            <stop offset="1" stopColor="#d6dce0" />
          </linearGradient>
          <linearGradient id="tinted-screen" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0" stopColor="#0f1a17" />
            <stop offset="1" stopColor="#081210" />
          </linearGradient>
          {DOSE_FILLS && Object.entries(DOSE_FILLS).map(([key, [a, b]]) => (
            <linearGradient id={`dose-${key}`} key={key} x1="0" y1="0" x2="0" y2="1">
              <stop offset="0" stopColor={a} />
              <stop offset="1" stopColor={b} />
            </linearGradient>
          ))}
        </defs>

        {/* cup warmer rail */}
        <g opacity=".85">
          {Array.from({ length: 10 }).map((_, i) => (
            <rect key={i} x={128 + i * 75} y={8} width={58} height={46} rx={22}
              fill="#eef1f2" stroke="#c3cbd0" strokeWidth="1.5" />
          ))}
        </g>

        {/* outer silver ears */}
        <rect x={20} y={62} width={58} height={760} rx={24} fill="url(#chromeEar)" stroke="#57626b" />
        <rect x={922} y={62} width={58} height={760} rx={24} fill="url(#chromeEar)" stroke="#57626b" />

        {/* top chrome trim */}
        <rect x={64} y={62} width={872} height={28} rx={5} fill="url(#chromeBar)" stroke="#5c666f" />

        {/* black fascia */}
        <rect x={64} y={90} width={872} height={172} fill="url(#blackFascia)" stroke="#0a0c0e" />
        <text x={92} y={116} fill="#e9edf1" fontStyle="italic" fontFamily="Georgia, serif" fontSize="15" opacity=".8">Aurelia</text>

        {/* LCD display */}
        <rect x={92} y={126} width={232} height={78} fill="url(#tinted-screen)" stroke="#1c2a26" />
        <text x={108} y={158} fill="#5eead4" fontFamily="Consolas, monospace" fontSize="17" letterSpacing="1">
          {power ? machineStatus : 'OFF'}
        </text>
        <text x={108} y={186} fill="#a7f3d0" fontFamily="Consolas, monospace" fontSize="20" fontWeight="700">
          {power ? `${temperature.toFixed(1)} C` : '--.- C'}
        </text>

        {/* menu / utility keypad under the display */}
        <UtilityKeypad power={power} heating={heating} onUtility={onUtility} />

        {/* swirl logo + script mark, center of fascia */}
        <path d="M470 118 C 505 105, 545 105, 575 128 C 600 146, 560 150, 535 140 C 505 128, 460 132, 470 118 Z"
          fill="#d7dde1" opacity=".9" />
        <text x={455} y={175} fill="#9aa4ab" fontFamily="Georgia, serif" fontSize="46" fontWeight="900" opacity=".55">S</text>
        <text x={600} y={168} fill="#f8fafc" fontStyle="italic" fontFamily="Georgia, serif" fontSize="26" opacity=".92">Aurelia</text>
        <text x={870} y={112} fill="#f8fafc" fontStyle="italic" fontFamily="Georgia, serif" fontSize="13" opacity=".8">Aurelia</text>

        {/* caution sticker */}
        <g opacity=".85">
          <rect x={792} y={220} width={94} height={24} rx={2} fill="#f59e0b" />
          <text x={800} y={237} fill="#111" fontSize="10" fontWeight="800">CAUTION HOT</text>
        </g>

        {/* silver main body */}
        <rect x={64} y={262} width={872} height={520} fill="url(#silverBody)" stroke="#5b646c" />
        <rect x={64} y={262} width={872} height={520} fill="url(#silverBody)" opacity=".001" />

        {/* vertical brushed lines overlay */}
        <g opacity=".18">
          {Array.from({ length: 60 }).map((_, i) => (
            <line key={i} x1={70 + i * 14.5} y1={264} x2={70 + i * 14.5} y2={780} stroke="#ffffff" strokeWidth="1" />
          ))}
        </g>

        {/* steam + hot water wands, left and right */}
        <SteamAssembly cx={92} active={pump} mirror={false} />
        <SteamAssembly cx={908} active={pump} mirror={true} />

        {/* gauge + sight glass cluster */}
        <GaugeCluster x={140} waterLevel={waterLevel} temperature={temperature} power={power} />

        {/* group 1 */}
        <GroupHead cx={400} group={g1} label="Group 1" onPress={(i) => onBrew('g1', i)} />

        {/* info plate, center */}
        <InfoPlate x={500} />

        {/* group 2 */}
        <GroupHead cx={800} group={g2} label="Group 2" onPress={(i) => onBrew('g2', i)} />

        {/* drip tray grille */}
        <rect x={90} y={686} width={820} height={70} fill="url(#chromeBar)" stroke="#6b747c" />
        <g opacity=".6">
          {Array.from({ length: 44 }).map((_, i) => (
            <rect key={i} x={100 + i * 18.4} y={694} width={10} height={54} fill="#aeb6bb" stroke="#8f979d" />
          ))}
        </g>

        {/* bottom black plinth with logo */}
        <rect x={64} y={764} width={872} height={62} fill="#111417" />
        <rect x={430} y={782} width={30} height={30} rx={4} fill="none" stroke="#e5e7eb" strokeWidth="2" />
        <text x={437} y={803} fill="#e5e7eb" fontWeight="900" fontSize="15">N</text>
        <text x={472} y={796} fill="#f1f5f9" fontWeight="900" fontSize="19" letterSpacing="1">nuova</text>
        <text x={472} y={816} fill="#f1f5f9" fontWeight="900" fontSize="19" letterSpacing="1.5">SIMONELLI</text>

        {!power && (
          <rect x={64} y={90} width={916} height={696} fill="#0a0e14" opacity=".38" />
        )}
      </svg>
    </div>
  );
}

function KeypadButton({ x, y, w, h, active, warm, label, icon, onClick }) {
  return (
    <g
      className="svg-btn"
      onClick={onClick}
      role="button"
      aria-label={label}
      cursor="pointer"
    >
      <rect x={x} y={y} width={w} height={h} rx={4}
        fill={active ? 'url(#dose-green)' : warm ? 'url(#dose-tan)' : 'url(#chromeBar)'}
        stroke="#4b545c" />
      <foreignObject x={x} y={y} width={w} height={h}>
        <div xmlns="http://www.w3.org/1999/xhtml" className="keypad-icon-wrap">
          {icon}
        </div>
      </foreignObject>
    </g>
  );
}

function UtilityKeypad({ power, heating, onUtility }) {
  const startX = 92;
  const y = 214;
  const size = 26;
  const gap = 6;
  return (
    <g>
      {UTILITY_BUTTONS.map((button, index) => (
        <KeypadButton
          key={button.label}
          x={startX + index * (size + gap)}
          y={y}
          w={size}
          h={size}
          active={index === 0 && power}
          warm={index === 2 && heating && power}
          label={button.label}
          icon={button.icon}
          onClick={() => onUtility(index)}
        />
      ))}
    </g>
  );
}

function GroupHead({ cx, group, label, onPress }) {
  const btnW = 32;
  const btnGap = 6;
  const totalW = GROUP_PROGRAMS.length * btnW + (GROUP_PROGRAMS.length - 1) * btnGap;
  const startX = cx - totalW / 2;
  const rowY = 276;

  return (
    <g className={group.active ? 'group-brewing' : ''}>
      {/* button tray */}
      <rect x={startX - 10} y={rowY - 10} width={totalW + 20} height={64} fill="#dfe4e7" stroke="#7c868d" />
      {GROUP_PROGRAMS.map((program, index) => {
        const bx = startX + index * (btnW + btnGap);
        const isActive = group.active && group.program === program.name;
        return (
          <g
            key={program.name}
            className="svg-btn"
            onClick={() => onPress(index)}
            cursor="pointer"
            role="button"
            aria-label={`${label} ${program.name}`}
          >
            <rect x={bx} y={rowY} width={btnW} height={44} rx={4}
              fill={`url(#dose-${program.color})`}
              stroke={isActive ? '#fde047' : '#4b545c'}
              strokeWidth={isActive ? 3 : 1} />
            <circle cx={bx + btnW / 2} cy={rowY + 30} r={9} fill="#f4f6f7" stroke="#8b949b" />
            {index === 4 ? (
              <rect x={bx + btnW / 2 - 4} y={rowY + 26} width={8} height={8} fill="#1f2937" />
            ) : (
              <text x={bx + btnW / 2} y={rowY + 34} textAnchor="middle" fontSize="10" fontWeight="800" fill="#1f2937">
                {program.icon}
              </text>
            )}
          </g>
        );
      })}

      {/* warning sticker */}
      <path d={`M ${cx - 8} 352 L ${cx + 8} 352 L ${cx} 336 Z`} fill="#f59e0b" opacity=".85" />

      {/* chrome bell / grouphead */}
      <ellipse cx={cx} cy={392} rx={72} ry={46} fill="url(#bellChrome)" stroke="#1c232a" />
      <rect x={cx - 60} y={420} width={30} height={40} rx={6} transform={`rotate(14 ${cx - 45} 440)`} fill="url(#steamRod)" stroke="#111" />
      <rect x={cx + 30} y={420} width={30} height={40} rx={6} transform={`rotate(-14 ${cx + 45} 440)`} fill="url(#steamRod)" stroke="#111" />

      {/* portafilter (basket + handle) */}
      <circle cx={cx} cy={438} r={30} fill="url(#basketChrome)" stroke="#0d1013" />
      <rect x={cx - 14} y={452} width={28} height={92} rx={12}
        transform={`rotate(24 ${cx} 452)`}
        fill="url(#portafilterHandle)" stroke="#050607" />

      {group.active && (
        <g className="coffee-pour">
          <rect x={cx - 5} y={468} width={3} height={46} fill="#7c2d12" opacity=".85" />
          <rect x={cx + 3} y={468} width={3} height={46} fill="#92400e" opacity=".7" />
        </g>
      )}
    </g>
  );
}

function SteamAssembly({ cx, active, mirror }) {
  const dir = mirror ? -1 : 1;
  return (
    <g opacity={active ? 1 : 0.92}>
      <rect x={cx - 10} y={266} width={20} height={26} rx={4} fill="#1c2126" stroke="#0a0c0e" />
      <rect
        x={cx - 8}
        y={280}
        width={16}
        height={190}
        rx={8}
        fill="url(#steamRod)"
        stroke="#22262b"
        transform={`rotate(${dir * 18} ${cx} 280)`}
      />
      <rect
        x={cx - 14 * dir}
        y={330}
        width={12}
        height={150}
        rx={6}
        fill="url(#steamRod)"
        stroke="#22262b"
        opacity=".85"
        transform={`rotate(${dir * 10} ${cx} 330)`}
      />
      {active && (
        <circle cx={cx + dir * 46} cy={476} r={5} fill="#e2e8f0" opacity=".55">
          <animate attributeName="r" values="3;9;3" dur="1.1s" repeatCount="indefinite" />
          <animate attributeName="opacity" values=".7;0;.7" dur="1.1s" repeatCount="indefinite" />
        </circle>
      )}
    </g>
  );
}

function GaugeCluster({ x, waterLevel, temperature, power }) {
  const tempRotation = power ? Math.min(128, Math.max(-115, (temperature - 82) * 12 - 80)) : -115;
  const levelHeight = power ? Math.max(0, Math.min(100, waterLevel)) : 0;
  const glassH = 130;
  const filledH = (levelHeight / 100) * (glassH - 8);

  return (
    <g>
      <circle cx={x + 20} cy={490} r={34} fill="url(#gaugeFace)" stroke="#4c545b" strokeWidth="2" />
      <line x1={x + 20} y1={490} x2={x + 20 + 22 * Math.cos((tempRotation - 90) * Math.PI / 180)}
        y2={490 + 22 * Math.sin((tempRotation - 90) * Math.PI / 180)} stroke="#c0392b" strokeWidth="2" />
      <circle cx={x + 20} cy={490} r={3} fill="#333" />

      <circle cx={x + 105} cy={470} r={54} fill="url(#gaugeFace)" stroke="#4c545b" strokeWidth="2" />
      <line x1={x + 105} y1={470} x2={x + 105 + 36 * Math.cos((tempRotation * 0.72 - 90) * Math.PI / 180)}
        y2={470 + 36 * Math.sin((tempRotation * 0.72 - 90) * Math.PI / 180)} stroke="#c0392b" strokeWidth="2.5" />
      <circle cx={x + 105} cy={470} r={4} fill="#333" />

      <rect x={x + 178} y={454} width={22} height={glassH} rx={6} fill="#0b1218" stroke="#39424a" strokeWidth="2" />
      <rect x={x + 182} y={454 + (glassH - 8 - filledH)} width={14} height={filledH} rx={4} fill="#38bdf8" opacity=".85" />
    </g>
  );
}

function InfoPlate({ x }) {
  const barW = 150;
  return (
    <g>
      <rect x={x} y={430} width={220} height={150} fill="#2e3944" stroke="#171d23" />
      <rect x={x + 6} y={436} width={barW} height={20} fill="#0e1114" />
      <text x={x + 12} y={450} fill="#f1f5f9" fontSize="10" fontWeight="800" letterSpacing="1">AURELIA</text>

      <rect x={x + 6} y={460} width={barW} height={24} fill="#0f6b3a" />
      <text x={x + 12} y={476} fill="#e7fbee" fontSize="9" fontWeight="700" letterSpacing=".5">TRADITIONAL ESPRESSO</text>

      <rect x={x + 6} y={487} width={barW} height={24} fill="#7c8792" />
      <text x={x + 12} y={503} fill="#f8fafc" fontSize="9" fontWeight="700" letterSpacing=".5">PERSONALIZED BEVERAGES</text>

      <rect x={x + 6} y={514} width={barW} height={24} fill="#9c1c17" />
      <text x={x + 12} y={530} fill="#fde8e6" fontSize="9" fontWeight="700" letterSpacing=".5">DIGITAL INTELLIGENCE</text>

      <rect x={x + 160} y={436} width={54} height={102} fill="#3c4854" />
      <text x={x + 165} y={450} fill="#cbd5e1" fontSize="6.5" letterSpacing=".4">
        <tspan x={x + 165} dy="0">TWO GROUP</tspan>
        <tspan x={x + 165} dy="9">VOLUMETRIC</tspan>
        <tspan x={x + 165} dy="9">ESPRESSO</tspan>
        <tspan x={x + 165} dy="9">SIMULATOR</tspan>
        <tspan x={x + 165} dy="9">WITH LIVE</tspan>
        <tspan x={x + 165} dy="9">BOILER AND</tspan>
        <tspan x={x + 165} dy="9">BREW FEEDBACK</tspan>
      </text>
    </g>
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

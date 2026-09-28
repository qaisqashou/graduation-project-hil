import { useState, useCallback, useEffect } from 'react';
import { AlignVerticalSpaceAround, Fan, Thermometer, Beaker, Waves, Power, RotateCcw, FlaskConical, Play, MousePointerClick, Link, Unlink, Wand2 } from 'lucide-react';
import { useSerial } from '../hooks/useSerial';

const Dashboard = () => {
  const [currentTime, setCurrentTime] = useState(new Date().toLocaleTimeString('en-GB'));
  
  useEffect(() => {
    const timer = setInterval(() => {
      setCurrentTime(new Date().toLocaleTimeString('en-GB'));
    }, 1000);
    return () => clearInterval(timer);
  }, []);

  // Sensor states (Inputs to the board)
  const [sensors, setSensors] = useState({
    temperature: 'COLD', // COLD, HOT, MISSING
    g1Flow: 'NO_FLOW', // FLOW, NO_FLOW, SLOW_FLOW
    g2Flow: 'NO_FLOW', // FLOW, NO_FLOW, SLOW_FLOW
    waterLevel: 'PRESENT', // PRESENT, LOW
    g1Button: 'RELEASED', // PRESSED, RELEASED
    g2Button: 'RELEASED', // PRESSED, RELEASED
  });

  // Actuator states (Outputs from the board)
  const [actuators, setActuators] = useState({
    ev1: 'CLOSED', // OPEN, CLOSED
    ev2: 'CLOSED',
    evl: 'CLOSED',
    heater: 'OFF', // ON, OFF
    pm: 'OFF', // ON, OFF
  });

  const [selectedComponent, setSelectedComponent] = useState(null);

  // Handle incoming serial messages
  const handleSerialMessage = useCallback((msg) => {
    if (msg.type === 'ACTUATOR_UPDATE' && msg.actuator) {
      setActuators(prev => ({ ...prev, [msg.actuator]: msg.value }));
    }
  }, []);

  const { connectionState, connect, disconnect, sendCommand } = useSerial(handleSerialMessage);

  // Toggle handlers
  const toggleTemp = () => {
    const states = ['COLD', 'HOT', 'MISSING'];
    setSensors(s => {
      const next = states[(states.indexOf(s.temperature) + 1) % 3];
      sendCommand({ type: 'SENSOR_UPDATE', sensor: 'temperature', value: next });
      return { ...s, temperature: next };
    });
  };

  const toggleG1Flow = () => {
    const states = ['NO_FLOW', 'FLOW', 'SLOW_FLOW'];
    setSensors(s => {
      const next = states[(states.indexOf(s.g1Flow) + 1) % 3];
      sendCommand({ type: 'SENSOR_UPDATE', sensor: 'g1Flow', value: next });
      return { ...s, g1Flow: next };
    });
  };

  const toggleG2Flow = () => {
    const states = ['NO_FLOW', 'FLOW', 'SLOW_FLOW'];
    setSensors(s => {
      const next = states[(states.indexOf(s.g2Flow) + 1) % 3];
      sendCommand({ type: 'SENSOR_UPDATE', sensor: 'g2Flow', value: next });
      return { ...s, g2Flow: next };
    });
  };

  const toggleLevel = () => {
    setSensors(s => {
      const next = s.waterLevel === 'PRESENT' ? 'LOW' : 'PRESENT';
      sendCommand({ type: 'SENSOR_UPDATE', sensor: 'waterLevel', value: next });
      return { ...s, waterLevel: next };
    });
  };

  const toggleG1Btn = () => {
    setSensors(s => {
      const next = s.g1Button === 'RELEASED' ? 'PRESSED' : 'RELEASED';
      sendCommand({ type: 'SENSOR_UPDATE', sensor: 'g1Button', value: next });
      return { ...s, g1Button: next };
    });
  };

  const toggleG2Btn = () => {
    setSensors(s => {
      const next = s.g2Button === 'RELEASED' ? 'PRESSED' : 'RELEASED';
      sendCommand({ type: 'SENSOR_UPDATE', sensor: 'g2Button', value: next });
      return { ...s, g2Button: next };
    });
  };

  const renderSelectedComponentPanel = () => {
    if (!selectedComponent) {
      return (
        <div className="mt-8 text-center pb-4">
          <p className="text-gray-500 text-sm">Select a component to inspect its live state and analyze it with AI.</p>
        </div>
      );
    }

    let title, badge, Icon, onToggle, iconColor;
    switch (selectedComponent) {
      case 'temperature': 
        title = 'Temperature Sensor'; badge = sensors.temperature; Icon = Thermometer; onToggle = toggleTemp; 
        iconColor = 'text-blue-500'; 
        break;
      case 'g1Flow': 
        title = 'Flow Sensor 1'; badge = sensors.g1Flow; Icon = Waves; onToggle = toggleG1Flow; 
        iconColor = 'text-blue-500'; 
        break;
      case 'g2Flow': 
        title = 'Flow Sensor 2'; badge = sensors.g2Flow; Icon = Waves; onToggle = toggleG2Flow; 
        iconColor = 'text-blue-500'; 
        break;
      case 'waterLevel': 
        title = 'Water Level Probe'; badge = sensors.waterLevel; Icon = Beaker; onToggle = toggleLevel; 
        iconColor = 'text-hilGreen'; 
        break;
      case 'g1Button': 
        title = 'Group 1 Button'; badge = sensors.g1Button; Icon = MousePointerClick; onToggle = toggleG1Btn; 
        iconColor = 'text-hilOrange'; 
        break;
      case 'g2Button': 
        title = 'Group 2 Button'; badge = sensors.g2Button; Icon = MousePointerClick; onToggle = toggleG2Btn; 
        iconColor = 'text-hilOrange'; 
        break;
      default: return null;
    }

    return (
      <div className="mt-8 bg-[#131316] border border-gray-800/80 rounded-2xl p-6 flex items-center justify-between shadow-lg">
        <div className="flex items-center gap-6">
          <div className="flex items-center justify-center p-3 rounded-xl border border-gray-800 bg-[#1a1a1f]">
            <Icon className={`w-8 h-8 ${iconColor}`} />
          </div>
          <div>
            <div className="flex items-center gap-3 mb-1">
              <h3 className="text-lg font-bold text-white tracking-wide">{title}</h3>
              <span className="bg-gray-800/80 text-blue-400 text-[10px] font-bold px-2 py-0.5 rounded uppercase tracking-wider">{badge.replace('_', ' ')}</span>
            </div>
            <p className="text-sm text-gray-400">
              Status <span className="text-hilGreen font-bold">Normal</span> · Sensor / input
            </p>
          </div>
        </div>
        <div className="flex items-center gap-3">
          <button onClick={onToggle} className="bg-transparent border border-gray-700 hover:bg-gray-800 text-white px-5 py-2.5 rounded-full font-bold transition-colors flex items-center gap-2 text-sm">
            <Power className="w-4 h-4" /> Toggle state
          </button>
          <button className="bg-transparent border border-gray-700 hover:bg-gray-800 text-white px-5 py-2.5 rounded-full font-bold transition-colors flex items-center gap-2 text-sm">
            <Wand2 className="w-4 h-4" /> Analyze with AI
          </button>
        </div>
      </div>
    );
  };

  return (
    <div className="w-full p-8 flex flex-col gap-8 h-full overflow-y-auto pb-32 custom-scrollbar">

      {/* 1. TOP NAVIGATION BAR */}
      <div className="flex justify-between items-center w-full">
        {/* Breadcrumbs */}
        <div className="text-sm font-medium">
          <span className="text-gray-500">Dashboard / </span>
          <span className="text-white">Overview</span>
        </div>

        {/* Right Menu (Time & Actions) */}
        <div className="flex items-center gap-6">
          <div className="text-right leading-tight">
            <div className="text-white font-bold text-sm tracking-wider">{currentTime}</div>
            <div className={`text-[10px] font-bold tracking-widest ${connectionState === 'CONNECTED' ? 'text-hilGreen' : 'text-gray-500'}`}>
              HIL-01 · {connectionState}
            </div>
          </div>
          <div className="flex gap-3">
            <button 
              onClick={connectionState === 'CONNECTED' ? disconnect : connect}
              className={`w-9 h-9 rounded-full border flex justify-center items-center transition-colors ${
                connectionState === 'CONNECTED' 
                  ? 'bg-hilGreen/10 border-hilGreen/30 text-hilGreen hover:bg-hilGreen/20'
                  : 'bg-transparent border-gray-800 text-gray-400 hover:text-white hover:bg-gray-800'
              }`}
            >
              {connectionState === 'CONNECTED' ? <Unlink className="w-4 h-4" /> : <Link className="w-4 h-4" />}
            </button>
          </div>
        </div>
      </div>

      {/* 2. HEADER & STATUS STRIP (Adapted to match image) */}
      <div className="flex justify-between items-start">
        <div>
          <div className="flex items-center gap-4 mb-3">
            <h1 className="text-3xl font-bold text-white tracking-tight">Coffee Machine HIL</h1>
            <span className="bg-hilGreen/10 text-hilGreen px-3 py-1 rounded-full text-xs font-bold border border-hilGreen/20 flex items-center gap-2">
              <span className="w-2 h-2 rounded-full bg-hilGreen"></span>
              Operational
            </span>
          </div>
          <div className="flex gap-6 text-sm text-hilText">
            <span className="flex items-center gap-2"><span className="w-2 h-2 rounded-full bg-hilGreen"></span> HIL Connected</span>
            <span className="flex items-center gap-2"><span className="w-2 h-2 rounded-full bg-hilGreen"></span> Control Board Connected</span>
            <span className="flex items-center gap-2"><span className="w-2 h-2 rounded-full bg-hilGreen"></span> Simulation Running</span>
          </div>
        </div>
        <div className="flex gap-3">
          <button className="bg-hilOrange hover:bg-orange-600 text-white px-6 py-2.5 rounded-full font-bold transition-colors flex items-center gap-2 text-sm shadow-lg shadow-hilOrange/20">
            ▶ Run Test
          </button>
          <button className="bg-[#242137] border border-[#322d4f] hover:bg-[#2c2844] text-indigo-300 px-6 py-2.5 rounded-full font-bold transition-colors flex items-center gap-2 text-sm ml-2 shadow-lg shadow-indigo-900/20">
            🪄 Ask AI
          </button>
        </div>
      </div>

      {/* 3. CONNECTION METRICS */}
      <div className="bg-hilCard/40 border border-gray-800/60 rounded-2xl p-6 flex justify-between items-center">
        <div className="flex-1">
          <p className="text-[10px] text-gray-500 font-bold tracking-widest mb-2">HIL CONNECTION</p>
          <p className={`font-bold flex items-center gap-2 text-sm ${connectionState === 'CONNECTED' ? 'text-white' : 'text-gray-500'}`}>
            <span className={`w-2 h-2 rounded-full ${connectionState === 'CONNECTED' ? 'bg-hilGreen' : 'bg-gray-600'}`}></span> {connectionState}
          </p>
        </div>
        <div className="flex-1">
          <p className="text-[10px] text-gray-500 font-bold tracking-widest mb-2">CONTROL BOARD</p>
          <p className={`font-bold flex items-center gap-2 text-sm ${connectionState === 'CONNECTED' ? 'text-white' : 'text-gray-500'}`}>
            <span className={`w-2 h-2 rounded-full ${connectionState === 'CONNECTED' ? 'bg-hilGreen' : 'bg-gray-600'}`}></span> {connectionState === 'CONNECTED' ? 'Connected' : 'Offline'}
          </p>
        </div>
        <div className="flex-1">
          <p className="text-[10px] text-gray-500 font-bold tracking-widest mb-2">SIMULATION</p>
          <p className="text-white font-bold flex items-center gap-2 text-sm"><span className="w-2 h-2 rounded-full bg-hilGreen"></span> Running</p>
        </div>
        <div className="flex-1">
          <p className="text-[10px] text-gray-500 font-bold tracking-widest mb-2">COMPONENTS</p>
          <p className="text-yellow-500 font-bold flex items-center gap-2 text-sm"><span className="w-2 h-2 rounded-full bg-yellow-500"></span> 9 / 10 responding</p>
        </div>
      </div>

      {/* 4. LIVE COMPONENTS GRID */}
      <div className="bg-hilCard/40 border border-gray-800/60 rounded-2xl p-6 pb-12">
        <div className="flex items-baseline gap-3 mb-8">
          <h2 className="text-xl font-bold text-white">Live Components</h2>
          <span className="text-sm text-gray-500">Real-time state of connected hardware</span>
        </div>

        {/* Actuators Row */}
        <div>
          <div className="border-b border-gray-800/80 pb-3 mb-6">
            <p className="text-[11px] font-bold tracking-widest text-gray-400">ACTUATORS / OUTPUTS · READ-ONLY FROM BOARD</p>
          </div>
          
          <div className="grid grid-cols-5 gap-4">
            
            <div className="bg-[#131316] border border-gray-800/80 rounded-2xl p-6 flex flex-col items-center justify-between h-[220px]">
              <span className="text-[10px] font-bold tracking-widest text-gray-400">GROUP 1 VALVE (EV1)</span>
              <AlignVerticalSpaceAround className={`w-16 h-16 stroke-[1] ${actuators.ev1 === 'OPEN' ? 'text-hilGreen' : 'text-gray-600'}`} />
              <div className={`px-3 py-1 rounded-full text-[10px] font-bold flex items-center gap-2 border ${actuators.ev1 === 'OPEN' ? 'bg-hilGreen/10 text-hilGreen border-hilGreen/20' : 'bg-gray-800/50 text-gray-400 border-gray-700/50'}`}>
                <span className={`w-2 h-2 rounded-full ${actuators.ev1 === 'OPEN' ? 'bg-hilGreen' : 'bg-gray-500'}`}></span> {actuators.ev1}
              </div>
            </div>

            <div className="bg-[#131316] border border-gray-800/80 rounded-2xl p-6 flex flex-col items-center justify-between h-[220px]">
              <span className="text-[10px] font-bold tracking-widest text-gray-400">GROUP 2 VALVE (EV2)</span>
              <AlignVerticalSpaceAround className={`w-16 h-16 stroke-[1] ${actuators.ev2 === 'OPEN' ? 'text-hilGreen' : 'text-gray-600'}`} />
              <div className={`px-3 py-1 rounded-full text-[10px] font-bold flex items-center gap-2 border ${actuators.ev2 === 'OPEN' ? 'bg-hilGreen/10 text-hilGreen border-hilGreen/20' : 'bg-gray-800/50 text-gray-400 border-gray-700/50'}`}>
                <span className={`w-2 h-2 rounded-full ${actuators.ev2 === 'OPEN' ? 'bg-hilGreen' : 'bg-gray-500'}`}></span> {actuators.ev2}
              </div>
            </div>

            <div className="bg-[#131316] border border-gray-800/80 rounded-2xl p-6 flex flex-col items-center justify-between h-[220px]">
              <span className="text-[10px] font-bold tracking-widest text-gray-400">BOILER FILL (EVL)</span>
              <AlignVerticalSpaceAround className={`w-16 h-16 stroke-[1] ${actuators.evl === 'OPEN' ? 'text-hilGreen' : 'text-gray-600'}`} />
              <div className={`px-3 py-1 rounded-full text-[10px] font-bold flex items-center gap-2 border ${actuators.evl === 'OPEN' ? 'bg-hilGreen/10 text-hilGreen border-hilGreen/20' : 'bg-gray-800/50 text-gray-400 border-gray-700/50'}`}>
                <span className={`w-2 h-2 rounded-full ${actuators.evl === 'OPEN' ? 'bg-hilGreen' : 'bg-gray-500'}`}></span> {actuators.evl}
              </div>
            </div>

            <div className="bg-[#131316] border border-gray-800/80 rounded-2xl p-6 flex flex-col items-center justify-between h-[220px]">
              <span className="text-[10px] font-bold tracking-widest text-gray-400">HEATER DEMAND</span>
              <Thermometer className={`w-16 h-16 stroke-[1] ${actuators.heater === 'ON' ? 'text-red-500' : 'text-gray-600'}`} />
              <div className={`px-3 py-1 rounded-full text-[10px] font-bold flex items-center gap-2 border ${actuators.heater === 'ON' ? 'bg-red-500/10 text-red-500 border-red-500/20' : 'bg-gray-800/50 text-gray-400 border-gray-700/50'}`}>
                <span className={`w-2 h-2 rounded-full ${actuators.heater === 'ON' ? 'bg-red-500' : 'bg-gray-500'}`}></span> {actuators.heater}
              </div>
            </div>

            <div className="bg-[#131316] border border-gray-800/80 rounded-2xl p-6 flex flex-col items-center justify-between h-[220px]">
              <span className="text-[10px] font-bold tracking-widest text-gray-400">PUMP (PM)</span>
              <Fan className={`w-16 h-16 stroke-[1] ${actuators.pm === 'ON' ? 'text-hilGreen' : 'text-gray-600'}`} />
              <div className={`px-3 py-1 rounded-full text-[10px] font-bold flex items-center gap-2 border ${actuators.pm === 'ON' ? 'bg-hilGreen/10 text-hilGreen border-hilGreen/20' : 'bg-gray-800/50 text-gray-400 border-gray-700/50'}`}>
                <span className={`w-2 h-2 rounded-full ${actuators.pm === 'ON' ? 'bg-hilGreen' : 'bg-gray-500'}`}></span> {actuators.pm}
              </div>
            </div>

          </div>
        </div>

        {/* Sensors Row */}
        <div className="mt-8">
          <div className="border-b border-gray-800/80 pb-3 mb-6">
            <p className="text-[11px] font-bold tracking-widest text-gray-400">SENSORS / INPUTS · TAP TO SIMULATE</p>
          </div>
          
          <div className="grid grid-cols-6 gap-4">
            
            <div onClick={() => setSelectedComponent('temperature')} className={`bg-[#131316] border ${selectedComponent === 'temperature' ? 'border-blue-500 ring-1 ring-blue-500' : 'border-gray-800/80 hover:border-gray-600'} transition-colors rounded-2xl p-4 flex flex-col items-center justify-between h-[200px] cursor-pointer`}>
              <span className="text-[10px] font-bold tracking-widest text-gray-400 text-center">TEMPERATURE</span>
              <Thermometer className={`w-12 h-12 stroke-[1] ${sensors.temperature === 'HOT' ? 'text-red-500' : sensors.temperature === 'COLD' ? 'text-blue-500' : 'text-yellow-500'}`} />
              <div className={`px-3 py-1 rounded-full text-[10px] font-bold flex items-center gap-2 border ${sensors.temperature === 'HOT' ? 'bg-red-500/10 text-red-500 border-red-500/20' : sensors.temperature === 'COLD' ? 'bg-blue-500/10 text-blue-500 border-blue-500/20' : 'bg-yellow-500/10 text-yellow-500 border-yellow-500/20'}`}>
                <span className={`w-2 h-2 rounded-full ${sensors.temperature === 'HOT' ? 'bg-red-500' : sensors.temperature === 'COLD' ? 'bg-blue-500' : 'bg-yellow-500'}`}></span> {sensors.temperature}
              </div>
            </div>

            <div onClick={() => setSelectedComponent('g1Flow')} className={`bg-[#131316] border ${selectedComponent === 'g1Flow' ? 'border-blue-500 ring-1 ring-blue-500' : 'border-gray-800/80 hover:border-gray-600'} transition-colors rounded-2xl p-4 flex flex-col items-center justify-between h-[200px] cursor-pointer`}>
              <span className="text-[10px] font-bold tracking-widest text-gray-400 text-center">G1 FLOWMETER</span>
              <Waves className={`w-12 h-12 stroke-[1] ${sensors.g1Flow === 'FLOW' ? 'text-blue-500' : sensors.g1Flow === 'SLOW_FLOW' ? 'text-yellow-500' : 'text-gray-600'}`} />
              <div className={`px-3 py-1 rounded-full text-[10px] font-bold flex items-center gap-2 border ${sensors.g1Flow === 'FLOW' ? 'bg-blue-500/10 text-blue-500 border-blue-500/20' : sensors.g1Flow === 'SLOW_FLOW' ? 'bg-yellow-500/10 text-yellow-500 border-yellow-500/20' : 'bg-gray-800/50 text-gray-400 border-gray-700/50'}`}>
                <span className={`w-2 h-2 rounded-full ${sensors.g1Flow === 'FLOW' ? 'bg-blue-500' : sensors.g1Flow === 'SLOW_FLOW' ? 'bg-yellow-500' : 'bg-gray-500'}`}></span> {sensors.g1Flow.replace('_', ' ')}
              </div>
            </div>

            <div onClick={() => setSelectedComponent('g2Flow')} className={`bg-[#131316] border ${selectedComponent === 'g2Flow' ? 'border-blue-500 ring-1 ring-blue-500' : 'border-gray-800/80 hover:border-gray-600'} transition-colors rounded-2xl p-4 flex flex-col items-center justify-between h-[200px] cursor-pointer`}>
              <span className="text-[10px] font-bold tracking-widest text-gray-400 text-center">G2 FLOWMETER</span>
              <Waves className={`w-12 h-12 stroke-[1] ${sensors.g2Flow === 'FLOW' ? 'text-blue-500' : sensors.g2Flow === 'SLOW_FLOW' ? 'text-yellow-500' : 'text-gray-600'}`} />
              <div className={`px-3 py-1 rounded-full text-[10px] font-bold flex items-center gap-2 border ${sensors.g2Flow === 'FLOW' ? 'bg-blue-500/10 text-blue-500 border-blue-500/20' : sensors.g2Flow === 'SLOW_FLOW' ? 'bg-yellow-500/10 text-yellow-500 border-yellow-500/20' : 'bg-gray-800/50 text-gray-400 border-gray-700/50'}`}>
                <span className={`w-2 h-2 rounded-full ${sensors.g2Flow === 'FLOW' ? 'bg-blue-500' : sensors.g2Flow === 'SLOW_FLOW' ? 'bg-yellow-500' : 'bg-gray-500'}`}></span> {sensors.g2Flow.replace('_', ' ')}
              </div>
            </div>

            <div onClick={() => setSelectedComponent('waterLevel')} className={`bg-[#131316] border ${selectedComponent === 'waterLevel' ? 'border-blue-500 ring-1 ring-blue-500' : 'border-gray-800/80 hover:border-gray-600'} transition-colors rounded-2xl p-4 flex flex-col items-center justify-between h-[200px] cursor-pointer`}>
              <span className="text-[10px] font-bold tracking-widest text-gray-400 text-center">WATER LEVEL</span>
              <Beaker className={`w-12 h-12 stroke-[1] ${sensors.waterLevel === 'PRESENT' ? 'text-hilGreen' : 'text-red-500'}`} />
              <div className={`px-3 py-1 rounded-full text-[10px] font-bold flex items-center gap-2 border ${sensors.waterLevel === 'PRESENT' ? 'bg-hilGreen/10 text-hilGreen border-hilGreen/20' : 'bg-red-500/10 text-red-500 border-red-500/20'}`}>
                <span className={`w-2 h-2 rounded-full ${sensors.waterLevel === 'PRESENT' ? 'bg-hilGreen' : 'bg-red-500'}`}></span> {sensors.waterLevel}
              </div>
            </div>

            <div onClick={() => setSelectedComponent('g1Button')} className={`bg-[#131316] border ${selectedComponent === 'g1Button' ? 'border-blue-500 ring-1 ring-blue-500' : 'border-gray-800/80 hover:border-gray-600'} transition-colors rounded-2xl p-4 flex flex-col items-center justify-between h-[200px] cursor-pointer`}>
              <span className="text-[10px] font-bold tracking-widest text-gray-400 text-center">G1 BUTTON</span>
              <MousePointerClick className={`w-12 h-12 stroke-[1] ${sensors.g1Button === 'PRESSED' ? 'text-hilOrange' : 'text-gray-600'}`} />
              <div className={`px-3 py-1 rounded-full text-[10px] font-bold flex items-center gap-2 border ${sensors.g1Button === 'PRESSED' ? 'bg-hilOrange/10 text-hilOrange border-hilOrange/20' : 'bg-gray-800/50 text-gray-400 border-gray-700/50'}`}>
                <span className={`w-2 h-2 rounded-full ${sensors.g1Button === 'PRESSED' ? 'bg-hilOrange' : 'bg-gray-500'}`}></span> {sensors.g1Button}
              </div>
            </div>

            <div onClick={() => setSelectedComponent('g2Button')} className={`bg-[#131316] border ${selectedComponent === 'g2Button' ? 'border-blue-500 ring-1 ring-blue-500' : 'border-gray-800/80 hover:border-gray-600'} transition-colors rounded-2xl p-4 flex flex-col items-center justify-between h-[200px] cursor-pointer`}>
              <span className="text-[10px] font-bold tracking-widest text-gray-400 text-center">G2 BUTTON</span>
              <MousePointerClick className={`w-12 h-12 stroke-[1] ${sensors.g2Button === 'PRESSED' ? 'text-hilOrange' : 'text-gray-600'}`} />
              <div className={`px-3 py-1 rounded-full text-[10px] font-bold flex items-center gap-2 border ${sensors.g2Button === 'PRESSED' ? 'bg-hilOrange/10 text-hilOrange border-hilOrange/20' : 'bg-gray-800/50 text-gray-400 border-gray-700/50'}`}>
                <span className={`w-2 h-2 rounded-full ${sensors.g2Button === 'PRESSED' ? 'bg-hilOrange' : 'bg-gray-500'}`}></span> {sensors.g2Button}
              </div>
            </div>

          </div>
        </div>

        {renderSelectedComponentPanel()}
      </div>
      
      {/* Bottom Action Bar */}
      <div className="absolute bottom-6 left-8 right-8 bg-[#131316] border border-gray-800/80 rounded-full py-3 px-6 flex items-center justify-between shadow-2xl">
        {/* Left Side: Status */}
        <div className="flex items-center gap-4">
          <div className="w-10 h-10 rounded-full border border-hilGreen bg-hilGreen/10 flex items-center justify-center text-hilGreen">
            <FlaskConical className="w-5 h-5" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <span className="text-hilGreen font-bold text-sm tracking-wide">TEST RUNNING</span>
              <span className="text-white font-bold text-sm">Warm-up Cycle</span>
            </div>
            <p className="text-gray-500 text-xs">Step 3 / 6 · elapsed 00:04:12</p>
          </div>
        </div>

        {/* Middle: Progress Bar */}
        <div className="flex-1 max-w-md mx-8">
          <div className="h-2 w-full bg-gray-800 rounded-full overflow-hidden">
            <div className="h-full bg-hilGreen rounded-full w-1/2"></div>
          </div>
        </div>

        {/* Right Side: Actions */}
        <div className="flex items-center gap-3">
          <button className="bg-hilOrange hover:bg-orange-600 text-white px-6 py-2.5 rounded-full font-bold transition-colors flex items-center gap-2 text-sm shadow-lg shadow-hilOrange/20">
            <Play className="w-4 h-4 fill-current" /> Run Test
          </button>
          <button className="bg-transparent border border-gray-700 hover:bg-gray-800 text-white px-5 py-2.5 rounded-full font-bold transition-colors flex items-center gap-2 text-sm">
            <Power className="w-4 h-4" /> Stop
          </button>
          <button className="bg-transparent border border-gray-700 hover:bg-gray-800 text-white px-5 py-2.5 rounded-full font-bold transition-colors flex items-center gap-2 text-sm">
            <RotateCcw className="w-4 h-4" /> Reset
          </button>
        </div>
      </div>
      
    </div>
  );
};

export default Dashboard;
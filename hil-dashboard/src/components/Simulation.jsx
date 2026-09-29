import { Settings2, Activity } from 'lucide-react';
import machineImg from '../assets/espresso-machine.png';

const Simulation = () => {
  return (
    <div className="w-full p-8 flex flex-col gap-8 h-full overflow-y-auto pb-32 custom-scrollbar">
      
      {/* 1. TOP NAVIGATION BAR */}
      <div className="flex justify-between items-center w-full">
        {/* Breadcrumbs */}
        <div className="text-sm font-medium">
          <span className="text-gray-500">Dashboard / </span>
          <span className="text-white">Simulation Environment</span>
        </div>
      </div>

      <div className="flex items-center gap-4 mb-2">
        <h1 className="text-3xl font-bold text-white tracking-tight">Virtual Machine Physics</h1>
        <span className="bg-blue-500/10 text-blue-400 px-3 py-1 rounded-full text-xs font-bold border border-blue-500/20 flex items-center gap-2">
          <Activity className="w-3 h-3" />
          Engine Active
        </span>
      </div>
      <p className="text-gray-400 text-sm max-w-3xl">
        Configure the physics and behavior of the virtual espresso machine. This environment runs in the background and responds to the Control Board's outputs via the HIL interface.
      </p>

      {/* Main Layout Grid */}
      <div className="grid grid-cols-3 gap-6 mt-4">
        
        {/* Left Side: Physics Configuration */}
        <div className="col-span-1 flex flex-col gap-6">
          
          <div className="bg-[#131316] border border-gray-800/80 rounded-2xl p-6">
            <div className="flex items-center gap-3 mb-6 border-b border-gray-800/80 pb-4">
              <Settings2 className="w-5 h-5 text-hilOrange" />
              <h2 className="text-lg font-bold text-white">Physics Parameters</h2>
            </div>

            <div className="flex flex-col gap-6">
              {/* Slider 1 */}
              <div>
                <div className="flex justify-between mb-2">
                  <span className="text-xs font-bold text-gray-400 tracking-wider">BOILER HEATING SPEED</span>
                  <span className="text-xs font-bold text-hilGreen">1.5 °C / sec</span>
                </div>
                <input type="range" className="w-full h-1 bg-gray-800 rounded-lg appearance-none cursor-pointer accent-hilOrange" min="0.1" max="5.0" step="0.1" defaultValue="1.5" />
              </div>

              {/* Slider 2 */}
              <div>
                <div className="flex justify-between mb-2">
                  <span className="text-xs font-bold text-gray-400 tracking-wider">PUMP FLOW RATE</span>
                  <span className="text-xs font-bold text-hilGreen">12 ml / sec</span>
                </div>
                <input type="range" className="w-full h-1 bg-gray-800 rounded-lg appearance-none cursor-pointer accent-hilOrange" min="1" max="30" step="1" defaultValue="12" />
              </div>

              {/* Slider 3 */}
              <div>
                <div className="flex justify-between mb-2">
                  <span className="text-xs font-bold text-gray-400 tracking-wider">BOILER FILL RATE</span>
                  <span className="text-xs font-bold text-hilGreen">20 ml / sec</span>
                </div>
                <input type="range" className="w-full h-1 bg-gray-800 rounded-lg appearance-none cursor-pointer accent-hilOrange" min="1" max="50" step="1" defaultValue="20" />
              </div>
            </div>
            
            <button className="w-full mt-8 bg-gray-800 hover:bg-gray-700 text-white py-2.5 rounded-xl font-bold transition-colors text-sm">
              Apply Changes
            </button>
          </div>
        </div>

        {/* Right Side: Visual Machine Diagram */}
        <div className="col-span-2 bg-[#131316] border border-gray-800/80 rounded-2xl p-6 flex flex-col">
          <div className="flex items-center justify-between mb-6 border-b border-gray-800/80 pb-4">
            <h2 className="text-lg font-bold text-white">Live System Visualization</h2>
            <div className="text-xs font-bold text-gray-500 tracking-widest uppercase">Nuova Simonelli Aurelia</div>
          </div>
          
          <div className="flex-1 bg-[#1a1a1f] rounded-xl border border-gray-800/50 flex items-center justify-center relative overflow-hidden p-8">
             <img src={machineImg} alt="Virtual Espresso Machine" className="w-full h-full object-contain filter drop-shadow-2xl" />
          </div>
        </div>

      </div>
    </div>
  );
};

export default Simulation;

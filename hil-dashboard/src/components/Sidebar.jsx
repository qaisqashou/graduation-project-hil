import { 
  Power, PanelLeftClose, PanelLeftOpen, SquareTerminal, Cpu, Settings, LayoutDashboard, FlaskConical, Activity
} from 'lucide-react';

const NavItem = ({ icon: Icon, label, isActive, isCollapsed, onClick }) => {
  return (
    <a 
      href="#" 
      onClick={(e) => { e.preventDefault(); onClick(label); }}
      className={`
        flex items-center transition-colors 
        ${isCollapsed ? 'justify-center py-4' : 'px-3 py-2.5 gap-4'} 
        rounded-xl
        ${isActive 
          ? (isCollapsed ? 'bg-gray-800/80 text-hilOrange border border-gray-700/50' : 'bg-gray-800/80 text-white border border-gray-700/50') 
          : 'text-hilText hover:text-white hover:bg-gray-800/40'
        }
      `}
      title={isCollapsed ? label : undefined}
    >
      <Icon className={`w-5 h-5 ${isActive && !isCollapsed ? 'text-hilOrange' : ''}`} />
      {!isCollapsed && <span className="text-sm font-medium">{label}</span>}
    </a>
  );
};

const Sidebar = ({ isCollapsed, setIsCollapsed, currentView, setCurrentView }) => {
  
  const navItems = [
    { icon: LayoutDashboard, label: 'Dashboard', section: 'Menu' },
    { icon: Activity, label: 'Simulation', section: 'Menu' },
    { icon: FlaskConical, label: 'Test Logs', section: 'Menu' },
    { icon: SquareTerminal, label: 'AI Diagnostics', section: 'Menu' },
  ];

  const renderSection = (sectionName) => {
    const items = navItems.filter(item => item.section === sectionName);
    return (
      <div className="flex flex-col gap-1 mb-6" key={sectionName}>
        {!isCollapsed && (
          <p className="text-[11px] text-gray-500 font-bold mb-2 px-3 tracking-widest uppercase">
            {sectionName}
          </p>
        )}
        {items.map(item => (
          <NavItem 
            key={item.label}
            icon={item.icon} 
            label={item.label} 
            isActive={currentView === item.label} 
            isCollapsed={isCollapsed}
            onClick={setCurrentView}
          />
        ))}
      </div>
    );
  };

  return (
    <div className={`bg-hilCard h-full flex flex-col border-r border-gray-800/60 flex-shrink-0 transition-all duration-300 ${isCollapsed ? 'w-[80px]' : 'w-[260px]'}`}>
      
      {/* Header / Logo */}
      <div className={`p-6 flex items-center ${isCollapsed ? 'justify-center' : 'justify-between'}`}>
        {isCollapsed ? (
          <div className="w-10 h-10 rounded-full bg-hilOrange flex items-center justify-center shadow-lg shadow-hilOrange/20 mb-4 mt-2">
            <Power className="w-5 h-5 text-white" strokeWidth={2.5} />
          </div>
        ) : (
          <>
            <div className="flex items-center gap-3">
              <div className="w-9 h-9 rounded-full bg-hilOrange flex items-center justify-center shadow-lg shadow-hilOrange/20">
                <Power className="w-5 h-5 text-white" strokeWidth={2.5} />
              </div>
              <span className="text-white font-bold tracking-wide text-xl">HIL Bench</span>
            </div>
            <PanelLeftClose 
              onClick={() => setIsCollapsed(true)} 
              className="w-5 h-5 text-gray-500 hover:text-gray-300 cursor-pointer transition-colors" 
            />
          </>
        )}
      </div>

      {isCollapsed && (
         <div className="flex justify-center mb-6">
            <PanelLeftOpen 
              onClick={() => setIsCollapsed(false)} 
              className="w-5 h-5 text-gray-500 hover:text-gray-300 cursor-pointer transition-colors" 
            />
         </div>
      )}

      {/* Navigation Links (Scrollable Area) */}
      <div className={`flex-1 overflow-y-auto custom-scrollbar ${isCollapsed ? 'px-2' : 'px-4'}`}>
        {renderSection('Menu')}
      </div>

      {/* Bottom Anchored Section (Widget + Settings) */}
      <div className="p-4 flex flex-col gap-4 mt-auto">
        {/* Hardware Monitor */}
        {!isCollapsed ? (
          <div className="bg-[#1a1a1f] p-4 rounded-2xl border border-gray-800/80">
            <div className="flex items-center gap-3 mb-2">
              <div className="w-6 h-6 rounded bg-hilOrange flex items-center justify-center text-white">
                 <Cpu className="w-4 h-4" />
              </div>
              <span className="text-sm font-bold text-white">Raspberry Pi 5</span>
            </div>
            <p className="text-xs text-gray-500">CPU 34% • 52°C • 8 CB • uptime 3d</p>
          </div>
        ) : (
          <div className="flex justify-center mb-4">
             <div className="w-10 h-10 rounded-full bg-[#1a1a1f] flex items-center justify-center border border-gray-800 text-hilOrange">
                <Cpu className="w-5 h-5" />
             </div>
          </div>
        )}

        {/* Settings */}
        <NavItem 
          icon={Settings} 
          label="Settings" 
          isActive={currentView === 'Settings'} 
          isCollapsed={isCollapsed}
          onClick={setCurrentView}
        />
      </div>

    </div>
  );
};

export default Sidebar;
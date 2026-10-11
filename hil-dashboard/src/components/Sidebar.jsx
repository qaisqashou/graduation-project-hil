import {
  Power, PanelLeftClose, PanelLeftOpen, SquareTerminal, Cpu,
  Settings, LayoutDashboard, FlaskConical, Activity, Radio, FileText,
} from 'lucide-react';

const NavItem = ({ icon: Icon, label, isActive, isCollapsed, onClick }) => (
  <a
    href="#"
    onClick={(e) => { e.preventDefault(); onClick(label); }}
    className={`
      flex items-center transition-colors rounded-xl
      ${isCollapsed ? 'justify-center py-4' : 'px-3 py-2.5 gap-4'}
      ${isActive
        ? (isCollapsed ? 'bg-gray-800/80 text-hilOrange border border-gray-700/50' : 'bg-gray-800/80 text-white border border-gray-700/50')
        : 'text-hilText hover:text-white hover:bg-gray-800/40'
      }
    `}
    title={isCollapsed ? label : undefined}
  >
    <Icon className={`w-5 h-5 flex-shrink-0 ${isActive && !isCollapsed ? 'text-hilOrange' : ''}`} />
    {!isCollapsed && <span className="text-sm font-medium">{label}</span>}
  </a>
);

const Sidebar = ({ isCollapsed, setIsCollapsed, currentView, setCurrentView }) => {
  const navItems = [
    { icon: LayoutDashboard, label: 'Overview' },
    { icon: FlaskConical,    label: 'Test Runner' },
    { icon: Radio,           label: 'Live Signals' },
    { icon: Cpu,             label: 'Interactive' },
    { icon: Activity,        label: 'Simulation' },
    { icon: FileText,        label: 'Logs' },
    { icon: SquareTerminal,  label: 'AI Diagnostics' },
  ];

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
              <span className="text-white font-bold tracking-wide text-base whitespace-nowrap" title="ECB-HIL-AI: AI-Assisted HIL Testing for Electronic Control Boards">ECB-HIL-AI</span>
            </div>
            <PanelLeftClose
              onClick={() => setIsCollapsed(true)}
              className="w-5 h-5 text-gray-500 hover:text-gray-300 cursor-pointer transition-colors"
            />
          </>
        )}
      </div>

      {isCollapsed && (
        <div className="flex justify-center mb-4">
          <PanelLeftOpen
            onClick={() => setIsCollapsed(false)}
            className="w-5 h-5 text-gray-500 hover:text-gray-300 cursor-pointer transition-colors"
          />
        </div>
      )}

      {/* Navigation */}
      <div className={`flex-1 overflow-y-auto custom-scrollbar ${isCollapsed ? 'px-2' : 'px-4'}`}>
        {!isCollapsed && (
          <p className="text-[11px] text-gray-500 font-bold mb-3 px-3 tracking-widest uppercase">Menu</p>
        )}
        <div className="flex flex-col gap-1 mb-6">
          {navItems.map((item) => (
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
      </div>

      {/* Bottom: Raspberry Pi widget + Settings */}
      <div className="p-4 flex flex-col gap-4 mt-auto">
        {!isCollapsed ? (
          <div className="bg-[#1a1a1f] p-4 rounded-2xl border border-gray-800/80">
            <div className="flex items-center gap-3 mb-1">
              <div className="w-6 h-6 rounded bg-hilOrange flex items-center justify-center text-white">
                <Cpu className="w-4 h-4" />
              </div>
              <span className="text-sm font-bold text-white">Raspberry Pi 5</span>
            </div>
            <p className="text-xs text-gray-500">HIL host - connect Arduino Mega via USB</p>
          </div>
        ) : (
          <div className="flex justify-center mb-2">
            <div className="w-10 h-10 rounded-full bg-[#1a1a1f] flex items-center justify-center border border-gray-800 text-hilOrange">
              <Cpu className="w-5 h-5" />
            </div>
          </div>
        )}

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
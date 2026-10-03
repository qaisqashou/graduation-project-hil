import { useState } from 'react';
import { HilProvider } from './context/HilContext';
import Sidebar from './components/Sidebar';
import Dashboard from './components/Dashboard';
import Simulation from './components/Simulation';
import TestRunner from './components/TestRunner';
import LiveSignals from './components/LiveSignals';
import InteractiveMachine from './components/InteractiveMachine';
import Logs from './components/Logs';
import AIDiagnostics from './components/AIDiagnostics';

function AppContent() {
  const [isCollapsed, setIsCollapsed] = useState(false);
  const [currentView, setCurrentView] = useState('Overview');

  const renderView = () => {
    switch (currentView) {
      case 'Overview':       return <Dashboard />;
      case 'Test Runner':    return <TestRunner />;
      case 'Live Signals':   return <LiveSignals />;
      case 'Interactive':    return <InteractiveMachine />;
      case 'Simulation':     return <Simulation />;
      case 'Logs':           return <Logs />;
      case 'AI Diagnostics': return <AIDiagnostics />;
      default:
        return (
          <div className="flex-1 flex items-center justify-center text-gray-500 text-lg font-bold">
            {currentView} - Coming Soon
          </div>
        );
    }
  };

  return (
    <div className="flex h-screen bg-hilBg text-white font-sans overflow-hidden">
      <Sidebar
        isCollapsed={isCollapsed}
        setIsCollapsed={setIsCollapsed}
        currentView={currentView}
        setCurrentView={setCurrentView}
      />
      <div className="flex-1 flex flex-col relative h-full overflow-hidden">
        {renderView()}
      </div>
    </div>
  );
}

function App() {
  return (
    <HilProvider>
      <AppContent />
    </HilProvider>
  );
}

export default App;

import { useState } from 'react';
import Sidebar from './components/Sidebar';
import Dashboard from './components/Dashboard';
import Simulation from './components/Simulation';

function App() {
  const [isCollapsed, setIsCollapsed] = useState(false);
  const [currentView, setCurrentView] = useState('Dashboard');

  return (
    <div className="flex h-screen bg-hilBg text-white font-sans overflow-hidden">
      {/* Left Sidebar */}
      <Sidebar 
        isCollapsed={isCollapsed} 
        setIsCollapsed={setIsCollapsed} 
        currentView={currentView} 
        setCurrentView={setCurrentView} 
      />
      
      {/* Main Content Area (Right Side) */}
      <div className="flex-1 flex flex-col relative h-full">
        {currentView === 'Dashboard' ? (
          <Dashboard />
        ) : currentView === 'Simulation' ? (
          <Simulation />
        ) : (
          <div className="flex-1 flex items-center justify-center text-gray-500 text-xl font-bold">
            {currentView} Screen (Empty)
          </div>
        )}
      </div>
    </div>
  );
}

export default App;

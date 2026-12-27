import { useState } from 'react';
import { Download, Trash2, FileText, CheckCircle, XCircle, AlertTriangle, Clock } from 'lucide-react';
import { useHil } from '../context/HilContext';

const ResultBadge = ({ result }) => {
  const map = {
    pass:          { icon: CheckCircle,   color: 'text-hilGreen', bg: 'bg-hilGreen/10' },
    fail:          { icon: XCircle,       color: 'text-red-400',  bg: 'bg-red-400/10' },
    needs_review:  { icon: AlertTriangle, color: 'text-yellow-400', bg: 'bg-yellow-400/10' },
    not_started:   { icon: Clock,         color: 'text-gray-400', bg: 'bg-gray-800/50' },
    running:       { icon: Clock,         color: 'text-blue-400', bg: 'bg-blue-400/10' },
    unsafe_to_test:{ icon: AlertTriangle, color: 'text-orange-400', bg: 'bg-orange-400/10' },
  };
  const s = map[result] ?? map.not_started;
  const Icon = s.icon;
  return (
    <span className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-bold ${s.bg} ${s.color}`}>
      <Icon className="w-3 h-3" />
      {result?.replace('_', ' ').toUpperCase()}
    </span>
  );
};

const formatOutputs = (obj) => {
  if (!obj) return '-';
  return Object.entries(obj)
    .map(([k, v]) => `${k.toUpperCase()}=${v === 1 ? 'ON' : v === 0 ? 'OFF' : v === null ? 'NOT WIRED' : v}`)
    .join(' | ');
};

const Logs = () => {
  const { hilState, dispatch } = useHil();
  const { log } = hilState;
  const [filter, setFilter] = useState('all');

  const filteredLog = filter === 'all'
    ? log
    : log.filter((row) => row.result === filter);

  // ── Export JSON ───────────────────────────────────────────────────────────
  const exportJSON = () => {
    const blob = new Blob([JSON.stringify(log, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `hil-log-${new Date().toISOString().slice(0, 19).replace(/:/g, '-')}.json`;
    a.click();
    URL.revokeObjectURL(url);
  };

  // ── Export CSV ────────────────────────────────────────────────────────────
  const exportCSV = () => {
    const headers = ['test_id', 'timestamp', 'machine_state', 'expected_outputs', 'actual_outputs', 'simulated_inputs', 'fault_injected', 'result', 'note', 'ai_diagnosis'];
    const rows = log.map((row) => [
      row.test_id ?? '',
      row.timestamp ?? '',
      row.machine_state ?? '',
      formatOutputs(row.expected_outputs),
      formatOutputs(row.actual_outputs),
      formatOutputs(row.simulated_inputs),
      row.fault_injected ?? 'none',
      row.result ?? '',
      row.note ?? '',
      row.ai_diagnosis ?? '',
    ]);
    const csv = [headers.join(','), ...rows.map((r) => r.map((c) => `"${c}"`).join(','))].join('\n');
    const blob = new Blob([csv], { type: 'text/csv' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `hil-log-${new Date().toISOString().slice(0, 19).replace(/:/g, '-')}.csv`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="w-full p-8 flex flex-col gap-6 flex-1 min-h-0 overflow-y-auto pb-8 custom-scrollbar">

      {/* Header */}
      <div>
        <div className="text-sm font-medium mb-4">
          <span className="text-gray-500">ECB-HIL-AI / </span>
          <span className="text-white">Logs</span>
        </div>
        <div className="flex items-start justify-between">
          <div>
            <h1 className="text-3xl font-bold text-white mb-1">Test Logs</h1>
            <p className="text-gray-400 text-sm">Evidence log for all completed HIL test runs. Export for AI diagnosis input.</p>
          </div>
          <div className="flex gap-3">
            <button
              onClick={exportJSON}
              disabled={log.length === 0}
              className="bg-blue-600/20 hover:bg-blue-600/30 disabled:opacity-40 text-blue-400 border border-blue-600/30 px-4 py-2 rounded-full font-bold transition-colors flex items-center gap-2 text-sm"
            >
              <Download className="w-4 h-4" /> Export JSON
            </button>
            <button
              onClick={exportCSV}
              disabled={log.length === 0}
              className="bg-hilGreen/10 hover:bg-hilGreen/20 disabled:opacity-40 text-hilGreen border border-hilGreen/20 px-4 py-2 rounded-full font-bold transition-colors flex items-center gap-2 text-sm"
            >
              <Download className="w-4 h-4" /> Export CSV
            </button>
            <button
              onClick={() => dispatch({ type: 'CLEAR_LOG' })}
              disabled={log.length === 0}
              className="bg-red-500/10 hover:bg-red-500/20 disabled:opacity-40 text-red-400 border border-red-500/20 px-4 py-2 rounded-full font-bold transition-colors flex items-center gap-2 text-sm"
            >
              <Trash2 className="w-4 h-4" /> Clear Log
            </button>
          </div>
        </div>
      </div>

      {/* Filter bar */}
      <div className="flex gap-2">
        {['all', 'pass', 'fail', 'needs_review'].map((f) => (
          <button
            key={f}
            onClick={() => setFilter(f)}
            className={`px-4 py-1.5 rounded-full text-xs font-bold transition-colors border ${
              filter === f
                ? 'bg-hilOrange text-white border-hilOrange'
                : 'text-gray-400 border-gray-700 hover:border-gray-500 hover:text-white'
            }`}
          >
            {f === 'all' ? `All (${log.length})` : f.replace('_', ' ').toUpperCase()}
          </button>
        ))}
      </div>

      {/* Log table */}
      {filteredLog.length === 0 ? (
        <div className="flex-1 flex flex-col items-center justify-center text-center py-24">
          <FileText className="w-16 h-16 text-gray-700 mb-4" />
          <p className="text-gray-500 text-lg font-bold mb-2">No log entries yet</p>
          <p className="text-gray-600 text-sm max-w-sm">
            Run a test in the Test Runner and record a Pass / Fail / Needs Review result to generate a log entry.
          </p>
        </div>
      ) : (
        <div className="bg-hilCard/40 border border-gray-800/60 rounded-2xl overflow-hidden">

          {/* Table header */}
          <div className="grid grid-cols-8 gap-2 px-4 py-3 border-b border-gray-800 bg-gray-900/30">
            {['#', 'TEST ID', 'TIMESTAMP', 'RESULT', 'MACHINE STATE', 'EXPECTED', 'ACTUAL', 'FAULT'].map((h) => (
              <p key={h} className="text-[10px] font-bold tracking-widest text-gray-500">{h}</p>
            ))}
          </div>

          {/* Rows */}
          {filteredLog.map((row, idx) => (
            <div
              key={row._id ?? idx}
              className="grid grid-cols-8 gap-2 px-4 py-3 border-b border-gray-800/50 hover:bg-gray-800/20 transition-colors items-start"
            >
              <span className="text-xs text-gray-500">{filteredLog.length - idx}</span>
              <span className="text-xs font-bold text-hilOrange">{row.test_id ?? '-'}</span>
              <span className="text-[10px] text-gray-400 font-mono break-all">{row.timestamp ? new Date(row.timestamp).toLocaleTimeString('en-GB') : '-'}</span>
              <div><ResultBadge result={row.result} /></div>
              <span className="text-xs text-gray-300">{row.machine_state ?? '-'}</span>
              <span className="text-[10px] text-gray-400 font-mono leading-tight break-all">{formatOutputs(row.expected_outputs)}</span>
              <span className="text-[10px] text-gray-400 font-mono leading-tight break-all">{formatOutputs(row.actual_outputs)}</span>
              <span className={`text-[10px] font-bold ${row.fault_injected && row.fault_injected !== 'none' ? 'text-orange-400' : 'text-gray-500'}`}>
                {row.fault_injected ?? 'none'}
              </span>
              {row.note && (
                <span className="col-span-7 col-start-2 text-[11px] text-gray-300">{row.note}</span>
              )}
            </div>
          ))}
        </div>
      )}

      {/* Log row count */}
      {log.length > 0 && (
        <p className="text-xs text-gray-600 text-right">{log.length} total log entries - {filteredLog.length} shown</p>
      )}
    </div>
  );
};

export default Logs;

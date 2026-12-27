import { useState } from 'react';
import { SquareTerminal, AlertTriangle, CheckCircle, XCircle, HelpCircle, ShieldAlert, Zap } from 'lucide-react';
import { useHil } from '../context/HilContext';
import { diagnose, EVIDENCE_TYPES, SAFETY_LEVELS } from '../domain/diagnosisRules';
import { TEST_CASES } from '../domain/testCases';

// ─── Evidence label ───────────────────────────────────────────────────────────
const EvidenceBadge = ({ status }) => {
  const map = {
    [EVIDENCE_TYPES.CONFIRMED]:      { label: 'Confirmed',       cls: 'bg-hilGreen/10 text-hilGreen border-hilGreen/20' },
    [EVIDENCE_TYPES.FOUND]:          { label: 'Found',           cls: 'bg-blue-400/10 text-blue-400 border-blue-400/20' },
    [EVIDENCE_TYPES.TO_BE_VERIFIED]: { label: 'To Be Verified',  cls: 'bg-yellow-400/10 text-yellow-400 border-yellow-400/20' },
    [EVIDENCE_TYPES.TO_BE_MEASURED]: { label: 'To Be Measured',  cls: 'bg-orange-400/10 text-orange-400 border-orange-400/20' },
    [EVIDENCE_TYPES.ASSUMPTION]:     { label: 'Assumption',      cls: 'bg-gray-700/50 text-gray-400 border-gray-600/50' },
  };
  const s = map[status] ?? map[EVIDENCE_TYPES.ASSUMPTION];
  return (
    <span className={`inline-block text-[9px] font-bold px-2 py-0.5 rounded-full border uppercase tracking-wider ${s.cls}`}>
      {s.label}
    </span>
  );
};

// ─── Safety level banner ──────────────────────────────────────────────────────
const SafetyBanner = ({ level }) => {
  if (level === SAFETY_LEVELS.SAFE) return null;
  const styles = {
    [SAFETY_LEVELS.CAUTION]: { cls: 'border-yellow-400/30 bg-yellow-400/5 text-yellow-400', icon: AlertTriangle, title: 'CAUTION' },
    [SAFETY_LEVELS.WARNING]: { cls: 'border-orange-400/30 bg-orange-400/5 text-orange-400', icon: ShieldAlert, title: 'WARNING - HIGH VOLTAGE RISK' },
    [SAFETY_LEVELS.DANGER]:  { cls: 'border-red-400/30 bg-red-400/5 text-red-400', icon: ShieldAlert, title: 'DANGER - DO NOT PROCEED WITHOUT QUALIFIED PERSONNEL' },
  };
  const s = styles[level];
  if (!s) return null;
  const Icon = s.icon;
  return (
    <div className={`border rounded-xl p-3 flex items-center gap-3 ${s.cls}`}>
      <Icon className="w-5 h-5 flex-shrink-0" />
      <span className="text-xs font-bold tracking-wide">{s.title}</span>
    </div>
  );
};

// ─── AIDiagnostics page ───────────────────────────────────────────────────────
const AIDiagnostics = () => {
  const { hilState } = useHil();
  const { log, activeTest, boardOutputs, simulation } = hilState;

  const [source, setSource] = useState('active'); // 'active' | 'log'
  const [selectedLogId, setSelectedLogId] = useState(null);

  // Choose which context to diagnose
  let diagTestId = null;
  let diagMismatch = {};
  let diagFaultMode = 'none';
  let diagExpected = null;
  let diagActual = null;

  if (source === 'active' && activeTest.id) {
    diagTestId = activeTest.id;
    diagFaultMode = simulation.faultMode;
    diagExpected = activeTest.expectedOutputs ?? {};
    diagActual = boardOutputs;
    // Build mismatch: { signalName: false } for each signal that doesn't match
    if (diagExpected) {
      for (const [k, v] of Object.entries(diagExpected)) {
        if (diagActual[k] === null) continue; // not wired: no evidence either way
        diagMismatch[k] = diagActual[k] === v;
      }
    }
    if (diagFaultMode === 'heater_no_rise') diagMismatch.heaterNoRise = true;
    if (diagActual.flow1Hz === 0 && diagFaultMode === 'no_flow_g1') diagMismatch.flowDetected = false;
  } else if (source === 'log') {
    const row = log.find((r) => r._id === selectedLogId) ?? log[log.length - 1];
    if (row) {
      diagTestId = row.test_id;
      diagFaultMode = row.fault_injected ?? 'none';
      diagExpected = row.expected_outputs ?? {};
      diagActual = row.actual_outputs ?? {};
      for (const [k, v] of Object.entries(diagExpected)) {
        if (diagActual[k] === null) continue; // not wired: no evidence either way
        diagMismatch[k] = diagActual[k] === v;
      }
      if (diagFaultMode === 'heater_no_rise') diagMismatch.heaterNoRise = true;
    }
  }

  const tc = TEST_CASES.find((t) => t.id === diagTestId);
  const diagnosis = diagTestId ? diagnose(diagTestId, diagMismatch, diagFaultMode) : null;

  return (
    <div className="w-full p-8 flex flex-col gap-6 flex-1 min-h-0 overflow-y-auto pb-8 custom-scrollbar">

      {/* Header */}
      <div>
        <div className="text-sm font-medium mb-4">
          <span className="text-gray-500">ECB-HIL-AI / </span>
          <span className="text-white">AI Diagnostics</span>
        </div>
        <div className="flex items-center gap-4 mb-1">
          <h1 className="text-3xl font-bold text-white">AI Diagnostics</h1>
          <span className="bg-indigo-500/10 text-indigo-400 px-3 py-1 rounded-full text-xs font-bold border border-indigo-500/20 flex items-center gap-1.5">
            <SquareTerminal className="w-3 h-3" /> Rule-based
          </span>
        </div>
        <p className="text-gray-400 text-sm max-w-2xl">
          Evidence-based diagnosis from documented HIL troubleshooting rules. Start with rule-based analysis before connecting an AI model.
          Diagnosis shows the mismatch, likely causes, evidence labels, and safety warnings.
        </p>
      </div>

      {/* Source selector */}
      <div className="flex gap-3">
        <button
          onClick={() => setSource('active')}
          className={`px-5 py-2 rounded-full text-sm font-bold transition-colors border ${
            source === 'active' ? 'bg-hilOrange text-white border-hilOrange' : 'text-gray-400 border-gray-700 hover:text-white'
          }`}
        >
          Active Test
        </button>
        <button
          onClick={() => setSource('log')}
          className={`px-5 py-2 rounded-full text-sm font-bold transition-colors border ${
            source === 'log' ? 'bg-hilOrange text-white border-hilOrange' : 'text-gray-400 border-gray-700 hover:text-white'
          }`}
        >
          From Log ({log.length} entries)
        </button>
      </div>

      {/* Log selector */}
      {source === 'log' && log.length > 0 && (
        <div className="flex flex-col gap-2">
          <p className="text-[11px] font-bold tracking-widest text-gray-500">SELECT LOG ENTRY</p>
          <div className="grid grid-cols-3 gap-2">
            {[...log].reverse().slice(0, 9).map((row) => (
              <button
                key={row._id}
                onClick={() => setSelectedLogId(row._id)}
                className={`text-left p-3 rounded-xl border text-sm transition-all ${
                  selectedLogId === row._id
                    ? 'border-hilOrange/50 bg-hilOrange/5 text-white'
                    : 'border-gray-800 bg-[#131316] text-gray-400 hover:border-gray-600'
                }`}
              >
                <div className="font-bold text-hilOrange text-xs mb-0.5">{row.test_id}</div>
                <div className="text-xs">{new Date(row.timestamp).toLocaleTimeString('en-GB')} - {row.result}</div>
              </button>
            ))}
          </div>
        </div>
      )}

      {/* No active test */}
      {source === 'active' && !activeTest.id && (
        <div className="flex-1 flex flex-col items-center justify-center text-center py-16">
          <Zap className="w-16 h-16 text-gray-700 mb-4" />
          <p className="text-gray-500 text-lg font-bold mb-2">No active test</p>
          <p className="text-gray-600 text-sm">Start a test in Test Runner, then return here for live diagnosis.</p>
        </div>
      )}

      {/* Diagnosis output */}
      {diagnosis && (
        <div className="flex flex-col gap-4">

          {/* Test context */}
          <div className="bg-[#131316] border border-gray-800/80 rounded-2xl p-5">
            <div className="flex items-center gap-3 mb-3">
              <span className="text-hilOrange text-xs font-bold tracking-widest">{diagTestId}</span>
              {tc && <span className="text-white font-bold">{tc.name}</span>}
              {diagFaultMode !== 'none' && (
                <span className="text-orange-400 text-[10px] font-bold bg-orange-400/10 px-2 py-0.5 rounded-full border border-orange-400/20">
                  FAULT: {diagFaultMode}
                </span>
              )}
            </div>
            <p className="text-xs text-gray-400">{diagnosis.summary}</p>
          </div>

          {/* Safety banner */}
          <SafetyBanner level={diagnosis.highestSafetyLevel} />

          {/* Expected vs actual quick view */}
          {diagExpected && Object.keys(diagExpected).length > 0 && (
            <div className="bg-[#131316] border border-gray-800/80 rounded-2xl p-5">
              <p className="text-[11px] font-bold tracking-widest text-gray-400 mb-3">SIGNAL MISMATCH ANALYSIS</p>
              <div className="grid grid-cols-4 gap-3">
                {Object.entries(diagExpected).map(([sig, exp]) => {
                  const actual = diagActual?.[sig];
                  if (actual === null) {
                    return (
                      <div key={sig} className="p-3 rounded-xl border border-gray-700/50 bg-gray-800/30">
                        <p className="text-[10px] font-bold text-gray-400 mb-1">{sig.toUpperCase()}</p>
                        <p className="text-xs text-gray-500">NOT WIRED - not checked</p>
                      </div>
                    );
                  }
                  const match = actual === exp;
                  return (
                    <div key={sig} className={`p-3 rounded-xl border ${match ? 'border-hilGreen/20 bg-hilGreen/5' : 'border-red-400/20 bg-red-400/5'}`}>
                      <p className="text-[10px] font-bold text-gray-400 mb-1">{sig.toUpperCase()}</p>
                      <p className="text-xs text-gray-500">Expected: <span className="text-white font-bold">{exp === 1 ? 'ON' : 'OFF'}</span></p>
                      <p className="text-xs text-gray-500">Actual: <span className={`font-bold ${match ? 'text-hilGreen' : 'text-red-400'}`}>{actual === 1 ? 'ON' : actual === 0 ? 'OFF' : '?'}</span></p>
                      {match ? <CheckCircle className="w-3.5 h-3.5 text-hilGreen mt-1" /> : <XCircle className="w-3.5 h-3.5 text-red-400 mt-1" />}
                    </div>
                  );
                })}
              </div>
            </div>
          )}

          {/* Matched rules */}
          {diagnosis.rules.length > 0 ? (
            <div className="flex flex-col gap-4">
              {diagnosis.rules.map((rule, i) => (
                <div key={i} className="bg-[#131316] border border-gray-800/80 rounded-2xl p-5">
                  <div className="flex items-start justify-between gap-4 mb-4">
                    <div className="flex-1">
                      <div className="flex items-center gap-2 mb-2">
                        <p className="text-[10px] font-bold tracking-widest text-gray-500">DIAGNOSIS {i + 1}</p>
                        <EvidenceBadge status={rule.evidence} />
                      </div>
                      <p className="text-white font-bold text-sm">{rule.cause}</p>
                    </div>
                  </div>

                  {/* Likely causes */}
                  <div className="mb-4">
                    <p className="text-[10px] font-bold tracking-widest text-gray-500 mb-2">LIKELY CAUSES</p>
                    <ul className="flex flex-col gap-1.5">
                      {rule.likelyCauses.map((cause, j) => (
                        <li key={j} className="text-xs text-gray-300 flex items-start gap-2">
                          <HelpCircle className="w-3 h-3 text-gray-500 mt-0.5 flex-shrink-0" />
                          {cause}
                        </li>
                      ))}
                    </ul>
                  </div>

                  {/* Safety note */}
                  {rule.safetyNote && (
                    <div className={`p-3 rounded-xl border mb-3 ${
                      rule.safetyLevel === SAFETY_LEVELS.DANGER  ? 'border-red-400/30 bg-red-400/5 text-red-400' :
                      rule.safetyLevel === SAFETY_LEVELS.WARNING ? 'border-orange-400/30 bg-orange-400/5 text-orange-400' :
                                                                   'border-yellow-400/30 bg-yellow-400/5 text-yellow-400'
                    }`}>
                      <p className="text-xs font-medium">{rule.safetyNote}</p>
                    </div>
                  )}

                  {/* Do not do */}
                  {rule.doNotDo?.length > 0 && (
                    <div className="border border-red-500/20 bg-red-500/5 rounded-xl p-3">
                      <p className="text-[10px] font-bold tracking-widest text-red-400 mb-2">DO NOT DO</p>
                      {rule.doNotDo.map((d, j) => (
                        <p key={j} className="text-xs text-red-300 flex items-start gap-2 mb-1">
                          <XCircle className="w-3 h-3 text-red-400 mt-0.5 flex-shrink-0" />
                          {d}
                        </p>
                      ))}
                    </div>
                  )}
                </div>
              ))}
            </div>
          ) : (
            <div className="bg-[#131316] border border-gray-800/80 rounded-2xl p-8 text-center">
              <CheckCircle className="w-12 h-12 text-hilGreen mx-auto mb-3" />
              <p className="text-white font-bold mb-1">No specific fault rules matched</p>
              <p className="text-gray-500 text-sm">All expected signals appear to match. Review the signal log for edge cases.</p>
            </div>
          )}

          {/* AI API placeholder */}
          <div className="bg-[#131316] border border-indigo-500/20 rounded-2xl p-4 flex items-center gap-4">
            <SquareTerminal className="w-6 h-6 text-indigo-400 flex-shrink-0" />
            <div>
              <p className="text-sm font-bold text-indigo-300">AI Model Integration (Planned)</p>
              <p className="text-xs text-gray-500">Once rule-based diagnosis is validated, connect a real AI model (Gemini/GPT) here for natural-language explanation and log correlation.</p>
            </div>
          </div>
        </div>
      )}

    </div>
  );
};

export default AIDiagnostics;

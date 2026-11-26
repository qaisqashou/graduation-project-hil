import { useEffect, useState } from 'react';
import { liveMirror } from '../diagnostics/liveMirror';

export default function LiveObservation() {
  const [code, setCode] = useState('');
  const [mode, setMode] = useState('');
  const [error, setError] = useState('');
  const [waiting, setWaiting] = useState(false);
  const [health, setHealth] = useState(liveMirror.health);
  useEffect(() => {
    const timer = setInterval(() => setHealth(liveMirror.health), 300);
    return () => clearInterval(timer);
  }, []);
  async function pair(e) {
    e.preventDefault();
    const form = new FormData(e.currentTarget);
    const build = Object.fromEntries(['commit','inoSha256','headerSha256','uploadDate']
      .map(key => [key, form.get(key)?.trim()]).filter(([,value]) => value));
    setWaiting(true);
    setError('');
    try { await liveMirror.start(code.trim(), mode, build); setCode(''); }
    catch (err) { setError(err.message); }
    finally { setWaiting(false); setHealth(liveMirror.health); }
  }
  return <section aria-label="Live hardware observation" className="rounded-xl border border-gray-700 p-4 space-y-3">
    <h2 className="font-semibold text-white">Live hardware observation</h2>
    {health.state === 'off' ? <form onSubmit={pair} className="flex flex-wrap items-end gap-3">
      <label>Collector pairing code<input type="password" required autoComplete="off" value={code}
        onChange={e => setCode(e.target.value)} className="block rounded bg-gray-800 p-2" /></label>
      <label>Run mode<select required value={mode} onChange={e => setMode(e.target.value)} className="block rounded bg-gray-800 p-2">
        <option value="" disabled>Choose run mode</option>
        <option value="real_hil">Physical bench</option><option value="mock">Mock hardware</option>
      </select></label>
      <details className="basis-full">
        <summary>Firmware upload record (optional)</summary>
        <p className="text-sm text-gray-300">Enter identifiers from the upload record. The Mega cannot verify this claim.</p>
        <div className="grid gap-2 sm:grid-cols-2">
          <label>Git commit<input name="commit" pattern="[a-fA-F0-9]{7,64}" className="block rounded bg-gray-800 p-2" /></label>
          <label>Upload date<input type="date" name="uploadDate" className="block rounded bg-gray-800 p-2" /></label>
          {['inoSha256','headerSha256'].map((name,i) => <label key={name}>{['hil_firmware.ino','FlowPulse.h'][i]} SHA-256
            <input name={name} pattern="[a-fA-F0-9]{64}" className="block rounded bg-gray-800 p-2" /></label>)}
        </div>
      </details>
      <button disabled={waiting} className="rounded bg-indigo-700 px-3 py-2">{waiting ? 'Pairing…' : 'Start observation'}</button>
    </form> : <>
      <p>Capture {health.state} · {health.mode} · Run <code>{health.run}</code></p>
      <p>USB {health.serial ?? 'unknown'} · Frame {health.hardware ?? 'unavailable'} {health.frameAgeMs != null && '(' + health.frameAgeMs + ' ms old at last update)'}
        {' · '}Evidence {health.through ?? 0} · Archive {health.archive ?? 'unknown'} {health.archivePart && '(part ' + health.archivePart + ')'}</p>
      {health.serial === 'ERROR' && <p role="alert">Dashboard USB error. Keepalives may have stopped even if valid frames are arriving. End the scenario using the established bench procedure.</p>}
      {health.missing?.length > 0 && <p role="status">Observation gaps: {health.missing.length} missing sequence ranges.</p>}
      {health.message && <p role="status">{health.message}</p>}
      <button className="rounded border border-gray-600 px-3 py-2" onClick={() => { liveMirror.stop(); setHealth(liveMirror.health); }}>Stop observation</button>
    </>}
    {health.state === 'off' && health.lastRun && <p>Last observed run <code>{health.lastRun}</code></p>}
    {error && <p role="alert">{error}</p>}
  </section>;
}

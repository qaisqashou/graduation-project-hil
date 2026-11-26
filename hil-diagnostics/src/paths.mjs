import { homedir } from 'node:os';
import { join } from 'node:path';

// Some stdio hosts omit LOCALAPPDATA when launching tools on Windows.
export function dataRoot() {
  const base = process.platform === 'win32'
    ? process.env.LOCALAPPDATA || join(homedir(), 'AppData', 'Local')
    : process.env.XDG_DATA_HOME || join(homedir(), '.local', 'share');
  return join(base, 'AureliaHIL');
}

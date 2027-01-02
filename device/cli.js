// Helpers shared by the humppa and HumppaEverything panels:
// expanding a path, picking a menu item by index or name, finding the package
// folder without asking the user to type it, and locating python/uv on macOS.
const { execFile } = require('child_process');
const fs = require('fs');
const os = require('os');
const path = require('path');

function unquote(value) {
    const text = String(value);
    return text.length >= 2 && text[0] === '"' && text[text.length - 1] === '"'
        ? text.slice(1, -1) : text;
}

function expand(value) {
    const text = unquote(value);
    return text.startsWith('~') ? os.homedir() + text.slice(1) : text;
}

function pick(value, list, fallback) {
    if (typeof value === 'number' || /^\d+$/.test(String(value))) {
        const index = Number(value);
        if (index >= 0 && index < list.length) return list[index];
        return fallback;
    }
    return list.indexOf(String(value)) >= 0 ? String(value) : fallback;
}

// Parse a 1-based track or slot number from either a number or menu text like
// "3 Keys", "5 (new track)", or "slot 2".
function parseIndex(value, fallback) {
    if (typeof value === 'number' && Number.isFinite(value) && value > 0) {
        return Math.floor(value);
    }
    const match = String(value || '').match(/\d+/);
    if (!match) return fallback;
    const parsed = parseInt(match[0], 10);
    return parsed > 0 ? parsed : fallback;
}

// Optional user config (~/.humppa/device.json) for non-default repo or python
// locations so the device panels never need editable path fields.
function readConfig() {
    try {
        const file = path.join(os.homedir(), '.humppa', 'device.json');
        if (!fs.existsSync(file)) return {};
        const parsed = JSON.parse(fs.readFileSync(file, 'utf8'));
        return parsed && typeof parsed === 'object' ? parsed : {};
    } catch {
        return {};
    }
}

// Find a local repository folder automatically: check an explicit override
// first, then the optional config file, then standard fallbacks (such as User
// Library), then the script's own parent folder when running inside the repo.
function findFolder(key, scriptDir, marker, fallbacks) {
    const config = readConfig();
    const tries = [];
    if (config[key]) tries.push(expand(config[key]));
    (fallbacks || []).forEach((item) => tries.push(expand(item)));
    if (scriptDir) tries.push(path.resolve(scriptDir, '..'));
    for (const dir of tries) {
        if (dir && fs.existsSync(path.join(dir, marker))) return dir;
    }
    return tries[0] || '';
}

// Collect uv-managed Python 3.10+ binaries installed under ~/.local/share/uv.
function uvPythons() {
    try {
        const root = path.join(os.homedir(), '.local', 'share', 'uv', 'python');
        if (!fs.existsSync(root)) return [];
        return fs.readdirSync(root)
            .filter((name) => name.startsWith('cpython-3.'))
            .sort()
            .reverse()
            .map((name) => path.join(root, name, 'bin', 'python3'))
            .filter((bin) => fs.existsSync(bin));
    } catch {
        return [];
    }
}

function pythonCandidates(configured) {
    const config = readConfig();
    const raw = [
        configured,
        config.python,
        ...uvPythons(),
        '/opt/homebrew/bin/python3',
        '/usr/local/bin/python3',
        '/usr/bin/python3',
        'python3',
    ].filter(Boolean);
    return Array.from(new Set(raw));
}

function uvCandidates(configured) {
    const config = readConfig();
    const raw = [
        configured,
        config.uv,
        '/opt/homebrew/bin/uv',
        '/usr/local/bin/uv',
        '~/.local/bin/uv',
        'uv',
    ].filter(Boolean);
    return Array.from(new Set(raw));
}

function probe(candidates, args, done) {
    const list = candidates.slice();
    if (!list.length) {
        done(null);
        return;
    }
    execFile(expand(list[0]), args, { timeout: 15000 }, (error) => {
        if (error) probe(list.slice(1), args, done);
        else done(list[0]);
    });
}

const resolved = {};

function resolveBinary(kind, field, candidates, done) {
    const cached = resolved[kind];
    if (cached) { done(cached); return; }
    const expanded = candidates.map(expand);
    const args = kind === 'python'
        ? ['-c', 'import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)']
        : ['--version'];
    probe(expanded, args, (found) => {
        resolved[kind] = found;
        done(found);
    });
}

function invalidate(kind) {
    delete resolved[kind];
}

function state() {
    return { python: resolved.python || null, uv: resolved.uv || null };
}

module.exports = {
    unquote,
    pick,
    expand,
    parseIndex,
    readConfig,
    findFolder,
    pythonCandidates,
    uvCandidates,
    probe,
    resolveBinary,
    invalidate,
    state,
};

// Helpers shared by the humppa and HumppaEverything panels:
// expanding a path, picking a menu item by index or name, and finding an
// interpreter on this machine. Keeping them in one file means a change to how
// python or uv is located is made once, for both panels.
const { execFile } = require('child_process');
const os = require('os');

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

module.exports = { unquote, pick, expand, probe, resolveBinary, invalidate, state };

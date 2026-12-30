// Humppa Everything, Max for Live front panel.
//
// One panel over three local engines, each of which is a program on this
// machine rather than code in this file:
//
//   humppa            arranges a band around a line, into the open set
//   the ableton tools generate chords and drums, into the open set
//   imagine-music     generates material with a model, to a file
//
// The device collects the choices, runs one command and reports what came back.
// Nothing here arranges or generates anything itself.
const maxAPI = require('max-api');
const { execFile } = require('child_process');
const os = require('os');

// The menu in make_device.py sends the index of the item, so this is the menu's
// list, in the menu's order.
const TOOLS = ['humppa: band', 'humppa: strings', 'humppa: organ',
    'ableton: chords', 'ableton: drums', 'ableton: harmonize',
    'ableton: reharmonize', 'imagine: generate'];

// Live launches from the Dock with no shell PATH, so neither python3 nor uv is
// on it. Each has a field, and these are the fallbacks.
const PYTHON_CANDIDATES = ['/opt/homebrew/bin/python3', '/usr/local/bin/python3',
    '/usr/bin/python3', 'python3'];
const UV_CANDIDATES = ['/opt/homebrew/bin/uv', '/usr/local/bin/uv',
    '~/.local/bin/uv', 'uv'];

const settings = {
    tool: TOOLS[0],
    source: 1,
    target: 2,
    slot: 1,
    key: '',
    scale: '',
    progression: '',
    timeSignature: '',
    style: '',
    humppa: '~/Music/Ableton/User Library/humppa',
    ableton: '~/Documents/koodi/ableton',
    imagine: '~/Documents/koodi/midi-thinker',
    python: 'python3',
    uv: 'uv',
};

function expand(value) {
    const text = String(value);
    return text.startsWith('~') ? os.homedir() + text.slice(1) : text;
}

function clip() {
    return String(settings.target) + ':' + String(settings.slot);
}

function pick(value, list, fallback) {
    if (typeof value === 'number' || /^\d+$/.test(String(value))) {
        const index = Number(value);
        return (index >= 0 && index < list.length) ? list[index] : fallback;
    }
    return list.indexOf(String(value)) >= 0 ? String(value) : fallback;
}

// What to run, for a set of settings. Pure, so it can be checked without Live.
function commandFor(chosen) {
    const tool = String(chosen.tool);
    const where = String(chosen.target) + ':' + String(chosen.slot);
    if (tool.indexOf('humppa') === 0) {
        const role = tool === 'humppa: band' ? 'band' : 'harmony';
        const args = ['-m', 'humppa', 'live', '--role', role,
            '--from-track', String(chosen.source),
            '--to-track', String(chosen.target),
            '--slot', String(chosen.slot), '--json'];
        if (tool === 'humppa: strings') args.push('--instrument', 'strings');
        if (tool === 'humppa: organ') args.push('--instrument', 'organ');
        return { program: chosen.python, args, cwd: expand(chosen.humppa), tool };
    }
    if (tool.indexOf('ableton') === 0) {
        const args = ['run', 'ableton_ui.py'];
        if (tool === 'ableton: drums') {
            args.push('--mode', 'drums');
            if (chosen.timeSignature) args.push('--time-signature', chosen.timeSignature);
            if (chosen.style) args.push('--style', chosen.style);
        } else {
            args.push('--mode', 'chords');
            if (chosen.key) args.push('--key', chosen.key);
            if (chosen.scale) args.push('--scale', chosen.scale);
            if (chosen.progression) args.push('--progression', chosen.progression);
        }
        if (tool === 'ableton: harmonize') {
            // the progression field carries the two clip references, "1:1,2:1"
            args.push('--harmonize',
                chosen.progression || (String(chosen.source) + ':1,' + where));
        }
        if (tool === 'ableton: reharmonize') args.push('--reharmonize');
        args.push('--to-live', where);
        return { program: chosen.uv, args, cwd: expand(chosen.ableton), tool };
    }
    return { program: chosen.uv, args: ['run', 'imagine-music.py', '--generate'],
        cwd: expand(chosen.imagine), tool };
}

function probe(candidates, done) {
    const list = candidates.slice();
    if (!list.length) {
        done(null);
        return;
    }
    execFile(expand(list[0]), ['--version'], { timeout: 15000 }, (error) => {
        if (error) probe(list.slice(1), done);
        else done(list[0]);
    });
}

let running = false;
const pending = [];
let resolvedPython = null;
let resolvedUv = null;

function say(text) {
    maxAPI.outlet(0, 'status', String(text));
}

function withBinary(kind, done) {
    const cached = kind === 'python' ? resolvedPython : resolvedUv;
    if (cached) {
        done(cached);
        return;
    }
    const field = kind === 'python' ? settings.python : settings.uv;
    const usual = kind === 'python' ? PYTHON_CANDIDATES : UV_CANDIDATES;
    const candidates = [expand(field)].concat(usual.map(expand));
    probe(candidates, (found) => {
        if (kind === 'python') resolvedPython = found;
        else resolvedUv = found;
        done(found);
    });
}

function run(command, done) {
    // Only one helper can own AbletonOSC's reply port at a time, so a second
    // press waits for the first instead of talking over it.
    if (running) {
        pending.push([command, done]);
        return;
    }
    running = true;
    const finish = () => {
        running = false;
        const next = pending.shift();
        if (next) run(next[0], next[1]);
    };
    const kind = command.tool.indexOf('humppa') === 0 ? 'python' : 'uv';
    withBinary(kind, (binary) => {
        if (!binary) {
            say('no ' + kind + ' found: set it in the field');
            finish();
            return;
        }
        execFile(binary, command.args, { cwd: command.cwd, timeout: 300000 },
            (error, stdout, stderr) => {
                const text = String(stdout || '').trim() || String(stderr || '').trim();
                const last = text ? text.split('\n').slice(-3).join(' ') : '';
                if (error) say(command.tool + ' failed: ' + (last || error.message));
                else say(command.tool + ': ' + last);
                if (done) done(error, text);
                finish();
            });
    });
}

function write() {
    const command = commandFor(settings);
    say('running ' + command.tool + ' ...');
    run(command);
}

maxAPI.addHandler('tool', (v) => { settings.tool = pick(v, TOOLS, TOOLS[0]); });
maxAPI.addHandler('source', (v) => { settings.source = Number(v) || 1; });
maxAPI.addHandler('target', (v) => { settings.target = Number(v) || 1; });
maxAPI.addHandler('slot', (v) => { settings.slot = Number(v) || 1; });
maxAPI.addHandler('key', (v) => { settings.key = String(v); });
maxAPI.addHandler('scale', (v) => { settings.scale = String(v); });
maxAPI.addHandler('progression', (v) => { settings.progression = String(v); });
maxAPI.addHandler('time-signature', (v) => { settings.timeSignature = String(v); });
maxAPI.addHandler('style', (v) => { settings.style = String(v); });
maxAPI.addHandler('humppa', (v) => { settings.humppa = String(v); });
maxAPI.addHandler('ableton', (v) => { settings.ableton = String(v); });
maxAPI.addHandler('imagine', (v) => { settings.imagine = String(v); });
maxAPI.addHandler('python', (v) => { settings.python = String(v); });
maxAPI.addHandler('uv', (v) => { settings.uv = String(v); });
maxAPI.addHandler('write', write);
maxAPI.addHandler('refresh', () => {
    say('ready: ' + settings.tool);
});

module.exports = { commandFor, TOOLS };

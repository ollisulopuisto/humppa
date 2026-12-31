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
const fs = require('fs');
const os = require('os');
const path = require('path');
const panel = require('./panel.js');

// The menu in make_device.py sends the index of the item, so this is the menu's
// list, in the menu's order.
const TOOLS = ['humppa: band', 'humppa: strings', 'humppa: organ',
    'ableton: chords', 'ableton: drums', 'ableton: harmonize',
    'ableton: reharmonize', 'imagine: generate'];

// The fields each tool's command reads. The panel shows these and hides the
// rest, and a value left behind in a hidden field cannot stop a press.
const HUMPPA = ['source', 'target', 'slot', 'humppa', 'python'];
const CHORDS = ['target', 'slot', 'key', 'scale', 'progression', 'ableton', 'uv'];
const USES = {
    'humppa: band': HUMPPA,
    'humppa: strings': HUMPPA,
    'humppa: organ': HUMPPA,
    'ableton: chords': CHORDS,
    'ableton: drums': ['target', 'slot', 'time-signature', 'style', 'ableton', 'uv'],
    'ableton: harmonize': ['source', 'target', 'slot', 'clips', 'ableton', 'uv'],
    'ableton: reharmonize': CHORDS,
    'imagine: generate': ['imagine', 'uv'],
};
const HIDEABLE = Array.from(new Set([].concat(...Object.values(USES))));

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
    clips: '',
    timeSignature: '',
    style: '',
    humppa: '~/Music/Ableton/User Library/humppa',
    // the other two are your folders; nothing here guesses where your
    // repositories live, and a press says which one is missing
    ableton: '',
    imagine: '',
    python: 'python3',
    uv: 'uv',
};

function unquote(value) {
    const text = String(value);
    return text.length >= 2 && text[0] === '"' && text[text.length - 1] === '"'
        ? text.slice(1, -1) : text;
}

function expand(value) {
    const text = unquote(value);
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
// A value that starts with "-" is an option to the tool that receives it, not a
// value, so it is refused here rather than handed over to mean something else.
const VALUE_FIELDS = { key: 'key', scale: 'scale', progression: 'progression',
    clips: 'clips', 'time-signature': 'timeSignature', style: 'style' };

function commandFor(chosen) {
    const tool = String(chosen.tool);
    const where = String(chosen.target) + ':' + String(chosen.slot);
    for (const name of (USES[tool] || []).filter((field) => VALUE_FIELDS[field])) {
        const given = chosen[VALUE_FIELDS[name]];
        const value = String(given === undefined ? '' : given);
        if (value.indexOf('-') === 0) {
            return { error: 'the ' + name + ' field starts with "-", which the tool '
                + 'would read as an option' };
        }
    }
    const needs = tool.indexOf('humppa') === 0 ? 'humppa'
        : (tool.indexOf('ableton') === 0 ? 'ableton' : 'imagine');
    if (!String(chosen[needs] || '').trim()) {
        return { error: 'set the ' + needs + ' folder first' };
    }
    if (tool.indexOf('humppa') === 0) {
        const role = tool === 'humppa: band' ? 'band' : 'harmony';
        const args = ['-m', 'humppa', 'live', '--role', role,
            '--from-track', String(chosen.source),
            '--to-track', String(chosen.target),
            '--slot', String(chosen.slot), '--next-slot', '--json'];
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
        } else if (tool === 'ableton: harmonize') {
            // the clips field is the pair the progression is inferred from, so
            // the progression field is not read at all here: a chord string
            // left over from the chords tool would mean something else
            args.push('--mode', 'chords');
            args.push('--harmonize',
                chosen.clips || (String(chosen.source) + ':1,' + where));
        } else {
            args.push('--mode', 'chords');
            if (chosen.key) args.push('--key', chosen.key);
            if (chosen.scale) args.push('--scale', chosen.scale);
            if (chosen.progression) args.push('--progression', chosen.progression);
        }
        if (tool === 'ableton: reharmonize') args.push('--reharmonize');
        args.push('--to-live', where);
        return { program: chosen.uv, args, cwd: expand(chosen.ableton), tool };
    }
    return { program: chosen.uv, args: ['run', 'imagine-music.py', '--generate'],
        cwd: expand(chosen.imagine), tool };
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

let running = false;
const pending = [];
let resolvedPython = null;
let resolvedUv = null;

const say = panel.log((...args) => maxAPI.outlet(...args));

// Which boxes a tool shows and which it hides, by their names in the patcher.
function view(tool) {
    const boxes = { show: [], hide: [] };
    const put = (shown, ...names) => {
        boxes[shown ? 'show' : 'hide'].push(...names.map((name) => 'obj-' + name));
    };
    const uses = USES[tool];
    for (const field of HIDEABLE) {
        const shown = uses.indexOf(field) >= 0;
        put(shown, field);
        if (field !== 'slot') put(shown, field + '-label');
    }
    // humppa takes the next free slot when the one named is taken; the ableton
    // tools write to the slot they are given
    const slot = uses.indexOf('slot') >= 0;
    const engine = tool.split(':')[0];
    put(slot && engine === 'humppa', 'slot-first-label');
    put(slot && engine !== 'humppa', 'slot-label');
    put(uses.indexOf('target') >= 0, 'target-name');
    for (const name of ['humppa', 'ableton', 'imagine']) put(name === engine, 'group-' + name);
    return boxes;
}

function redraw() {
    const boxes = view(settings.tool);
    boxes.hide.forEach((name) => maxAPI.outlet('panel', 'script', 'hide', name));
    boxes.show.forEach((name) => maxAPI.outlet('panel', 'script', 'show', name));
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
    const args = kind === 'python'
        ? ['-c', 'import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)']
        : ['--version'];
    probe(candidates, args, (found) => {
        if (kind === 'python') resolvedPython = found;
        else resolvedUv = found;
        done(found);
    });
}

function run(command, done) {
    // Only one helper can own AbletonOSC's reply port at a time, so a second
    // press waits for the first instead of talking over it.
    if (running) {
        if (pending.length >= 2) {
            say('busy: ' + running + ' and ' + pending.length + ' waiting; try again');
            return;
        }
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
        execFile(binary, command.args,
            { cwd: command.cwd, timeout: 300000, maxBuffer: 4 * 1024 * 1024 },
            (error, stdout, stderr) => {
                const text = String(stdout || '').trim() || String(stderr || '').trim();
                const last = text ? text.split('\n').slice(-3).join(' ') : '';
                if (done) done(error, text);
                else if (error) say(command.tool + ' failed: ' + (last || error.message));
                else say(command.tool + ': ' + last);
                finish();
            });
    });
}

function write() {
    const command = commandFor(settings);
    if (command.error) {
        say(command.error);
        return;
    }
    say('running ' + command.tool + ' ...');
    run(command);
}

maxAPI.addHandler('tool', (v) => {
    settings.tool = pick(v, TOOLS, TOOLS[0]);
    ready();
});
maxAPI.addHandler('source', (v) => { settings.source = Number(v) || 1; });
maxAPI.addHandler('target', (v) => {
    settings.target = Number(v) || 1;
    nameTarget();
});
maxAPI.addHandler('slot', (v) => { settings.slot = Number(v) || 1; });
maxAPI.addHandler('key', (v) => { settings.key = unquote(v); });
maxAPI.addHandler('scale', (v) => { settings.scale = unquote(v); });
maxAPI.addHandler('progression', (v) => { settings.progression = unquote(v); });
maxAPI.addHandler('clips', (v) => { settings.clips = unquote(v); });
maxAPI.addHandler('time-signature', (v) => { settings.timeSignature = unquote(v); });
maxAPI.addHandler('style', (v) => { settings.style = unquote(v); });
maxAPI.addHandler('humppa', (v) => { settings.humppa = unquote(v); });
maxAPI.addHandler('ableton', (v) => { settings.ableton = unquote(v); });
maxAPI.addHandler('imagine', (v) => { settings.imagine = unquote(v); });
maxAPI.addHandler('python', (v) => {
    settings.python = unquote(v);
    resolvedPython = null;
});
maxAPI.addHandler('uv', (v) => {
    settings.uv = unquote(v);
    resolvedUv = null;
});
maxAPI.addHandler('write', write);
// What to do next, said in the panel rather than in a manual: the first thing
// that would stop a press, and when nothing would, what the press will do.
function nextStep(tool) {
    if (tool === 'humppa: band') {
        return 'WRITE writes bass, guitar, keys and drums; it needs four free '
            + 'tracks after the source';
    }
    if (tool.indexOf('humppa') === 0) {
        return 'WRITE writes one part into the target track and slot';
    }
    if (tool === 'ableton: harmonize') {
        return 'set clips to the pair to infer from, like 1:1,2:2, then WRITE';
    }
    if (tool.indexOf('ableton') === 0) {
        return 'WRITE writes into the target track and slot, matching the set';
    }
    return 'WRITE generates a file in the imagine folder; it does not write a clip';
}

function advice(chosen) {
    const tool = String(chosen.tool);
    const needs = tool.indexOf('humppa') === 0 ? 'humppa'
        : (tool.indexOf('ableton') === 0 ? 'ableton' : 'imagine');
    if (!String(chosen[needs] || '').trim()) {
        return 'set the ' + needs + ' folder first: the install note says which one';
    }
    return nextStep(tool);
}

function ready() {
    redraw();
    say(settings.tool + ': ' + advice(settings));
}

let tracks = [];

function nameTarget() {
    maxAPI.outlet('target-name', panel.targetName(tracks, settings.target));
}

// Reading the set is humppa's job whichever tool is picked, so without the
// package there is nothing to read it with and the advice is all there is.
function refresh() {
    ready();
    const cwd = expand(settings.humppa);
    if (!fs.existsSync(path.join(cwd, 'humppa', '__main__.py'))) return;
    run({ tool: 'humppa: read', args: ['-m', 'humppa', 'live', '--list', '--json'], cwd },
        (error, text) => {
            let data = {};
            try {
                data = JSON.parse(text.split('\n').pop());
            } catch (err) {
                data = { error: 'could not read the set' };
            }
            if (!data.ok) {
                say(data.error || 'could not read the set');
                return;
            }
            tracks = data.tracks;
            nameTarget();
            say('read the set: ' + tracks.length + ' tracks');
        });
}

maxAPI.addHandler('refresh', refresh);
// the patcher sends this when the set opens, the way the humppa device does
maxAPI.addHandler('load', ready);

const startup = setTimeout(ready, 1500);
if (startup.unref) startup.unref();

module.exports = { commandFor, advice, view, TOOLS,
    state: () => ({ settings, resolvedPython, resolvedUv }) };

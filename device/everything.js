// Humppa Everything, Max for Live front panel.
//
// One panel over three local engines, each of which is a program on this
// machine rather than code in this file:
//
//   humppa            arranges a band around a line, into the open set
//   the ableton tools generate chords and drums, into the open set
//   imagine-music     generates material with a model, to a file
//
// Everything on the panel is a menu or toggle: no typing variables or paths.
// Engine folders and python/uv binaries are resolved automatically (with
// optional overrides in ~/.humppa/device.json).
const maxAPI = require('max-api');
const { execFile } = require('child_process');
const fs = require('fs');
const path = require('path');
const panel = require('./panel.js');
const cli = require('./cli.js');

// The menu in make_device.py sends the index of the item, so every list below
// is in the menu's exact order.
const TOOLS = ['humppa: band', 'humppa: strings', 'humppa: organ',
    'ableton: chords', 'ableton: drums', 'ableton: harmonize',
    'ableton: reharmonize', 'imagine: generate'];

const KEYS = ['auto', 'C', 'C#', 'D', 'Eb', 'E', 'F', 'F#', 'G', 'Ab', 'A', 'Bb', 'B'];
const SCALES = ['auto', 'major', 'minor', 'dorian', 'phrygian', 'lydian',
    'mixolydian', 'locrian', 'harmonic_minor', 'melodic_minor',
    'pentatonic_major', 'pentatonic_minor', 'blues'];
const PROGRESSIONS = ['auto', 'I IV V vi', 'I V vi IV', 'ii V I', 'I vi IV V',
    'i VI III VII', 'i iv v i', 'I IV I V', 'vi IV I V', 'i VII VI V'];
const TIME_SIGNATURES = ['auto', '4/4', '3/4', '6/8', '5/4', '7/8', '2/4', '12/8'];
const DRUM_STYLES = ['auto', 'rock', 'pop', 'jazz', 'funk', 'hip_hop', 'house',
    'techno', 'dnb', 'metal', 'prog_metal_7_8', 'ballad', 'waltz', 'shuffle'];
const CLIPS_PRESETS = ['auto', '1:1,2:1', '1:1,2:2', '1:1,3:1', '2:1,3:1'];

// The visible controls each tool uses. The panel shows these and hides the
// rest, and a value left behind in a hidden menu cannot stop a press.
const HUMPPA = ['source', 'target', 'slot', 'launch'];
const CHORDS = ['target', 'slot', 'key', 'scale', 'progression'];
const USES = {
    'humppa: band': HUMPPA,
    'humppa: strings': HUMPPA,
    'humppa: organ': HUMPPA,
    'ableton: chords': CHORDS,
    'ableton: drums': ['target', 'slot', 'time-signature', 'style'],
    'ableton: harmonize': ['source', 'target', 'slot', 'clips'],
    'ableton: reharmonize': CHORDS,
    'imagine: generate': [],
};
const HIDEABLE = Array.from(new Set([].concat(...Object.values(USES))));

const DEFAULT_HUMPPA = '~/Music/Ableton/User Library/humppa';
const HUMPPA_MARKER = path.join('humppa', '__main__.py');

function defaultFolder(engine) {
    const config = cli.readConfig();
    if (config[engine]) return config[engine];
    if (engine === 'humppa') {
        const found = cli.findFolder('humppa', __dirname, HUMPPA_MARKER, [DEFAULT_HUMPPA]);
        return found || DEFAULT_HUMPPA;
    }
    const marker = engine === 'ableton' ? 'ableton_ui.py' : 'imagine-music.py';
    const userLib = `~/Music/Ableton/User Library/${engine === 'imagine' ? 'midi-thinker' : engine}`;
    if (fs.existsSync(path.join(cli.expand(userLib), marker))) return userLib;
    return '';
}

const settings = {
    tool: TOOLS[0],
    source: 1,
    target: 2,
    slot: 1,
    launch: false,
    key: '',
    scale: '',
    progression: '',
    clips: '',
    timeSignature: '',
    style: '',
    humppa: defaultFolder('humppa'),
    // the other two are external repos; auto-detected from ~/.humppa/device.json
    // or User Library, never pointing at a personal checkout path by default
    ableton: defaultFolder('ableton'),
    imagine: defaultFolder('imagine'),
    python: 'python3',
    uv: 'uv',
};

// What to run, for a set of settings. Pure, so it can be checked without Live.
// A value that starts with "-" is an option to the tool that receives it, not a
// value, so it is refused here rather than handed over to mean something else.
const VALUE_FIELDS = { key: 'key', scale: 'scale', progression: 'progression',
    clips: 'clips', 'time-signature': 'timeSignature', style: 'style' };

function engineOf(tool) {
    return tool.split(':')[0];
}

// Why this press cannot run, or nothing when it can.
function refusal(tool, chosen) {
    for (const name of (USES[tool] || []).filter((field) => VALUE_FIELDS[field])) {
        if (String(chosen[VALUE_FIELDS[name]] || '').startsWith('-')) {
            return `the ${name} field starts with "-", which the tool would read as an option`;
        }
    }
    const engine = engineOf(tool);
    return String(chosen[engine] || '').trim()
        ? ''
        : `no ${engine} folder found: link it in User Library or ~/.humppa/device.json`;
}

function humppaArgs(tool, chosen) {
    const args = ['-m', 'humppa', 'live',
        '--role', tool === 'humppa: band' ? 'band' : 'harmony',
        '--from-track', String(chosen.source),
        '--to-track', String(chosen.target),
        '--slot', String(chosen.slot), '--next-slot', '--json'];
    if (chosen.launch) args.push('--fire');
    if (tool === 'humppa: strings') args.push('--instrument', 'strings');
    if (tool === 'humppa: organ') args.push('--instrument', 'organ');
    return args;
}

function abletonArgs(tool, chosen) {
    const where = `${chosen.target}:${chosen.slot}`;
    const args = ['run', 'ableton_ui.py', '--mode', tool === 'ableton: drums' ? 'drums' : 'chords'];
    const given = (option, value) => {
        if (value) args.push(option, value);
    };
    if (tool === 'ableton: drums') {
        given('--time-signature', chosen.timeSignature);
        given('--style', chosen.style);
    } else if (tool === 'ableton: harmonize') {
        // the clips menu is the pair the progression is inferred from, so
        // the progression menu is not read at all here
        given('--harmonize', chosen.clips || `${chosen.source}:1,${where}`);
    } else {
        given('--key', chosen.key);
        given('--scale', chosen.scale);
        given('--progression', chosen.progression);
    }
    if (tool === 'ableton: reharmonize') args.push('--reharmonize');
    args.push('--to-live', where);
    return args;
}

function commandFor(chosen) {
    const tool = String(chosen.tool);
    const error = refusal(tool, chosen);
    if (error) return { error };
    const engine = engineOf(tool);
    const cwd = cli.expand(chosen[engine]);
    if (engine === 'humppa') {
        return { program: chosen.python, args: humppaArgs(tool, chosen), cwd, tool };
    }
    const args = engine === 'ableton' ? abletonArgs(tool, chosen)
        : ['run', 'imagine-music.py', '--generate'];
    return { program: chosen.uv, args, cwd, tool };
}

let running = false;
const pending = [];

const say = panel.log((...args) => maxAPI.outlet(...args));

// Which boxes a tool shows and which it hides, by their names in the patcher.
function view(tool) {
    const boxes = { show: [], hide: [] };
    const put = (shown, ...names) => {
        boxes[shown ? 'show' : 'hide'].push(...names.map((name) => `obj-${name}`));
    };
    const uses = USES[tool];
    for (const field of HIDEABLE) {
        const shown = uses.indexOf(field) >= 0;
        put(shown, field);
        if (field !== 'slot') put(shown, `${field}-label`);
    }
    // humppa takes the next free slot when the one named is taken; the ableton
    // tools write to the slot they are given
    const slot = uses.indexOf('slot') >= 0;
    const engine = engineOf(tool);
    put(slot && engine === 'humppa', 'slot-first-label');
    put(slot && engine !== 'humppa', 'slot-label');
    for (const name of ['humppa', 'ableton', 'imagine']) put(name === engine, `group-${name}`);
    return boxes;
}

function redraw() {
    const boxes = view(settings.tool);
    boxes.hide.forEach((name) => maxAPI.outlet('panel', 'script', 'hide', name));
    boxes.show.forEach((name) => maxAPI.outlet('panel', 'script', 'show', name));
}

function withBinary(kind, done) {
    const field = kind === 'python' ? settings.python : settings.uv;
    const candidates = kind === 'python'
        ? cli.pythonCandidates(field)
        : cli.uvCandidates(field);
    cli.resolveBinary(kind, field, candidates, done);
}

function run(command, done) {
    // Only one helper can own AbletonOSC's reply port at a time, so a second
    // press waits for the first instead of talking over it.
    if (running) {
        if (pending.length >= 2) {
            say(`busy, with ${pending.length} waiting: try again`);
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
            say(`no ${kind} found: install ${kind} or set it in ~/.humppa/device.json`);
            finish();
            return;
        }
        execFile(binary, command.args,
            { cwd: command.cwd, timeout: 300000, maxBuffer: 4 * 1024 * 1024 },
            (error, stdout, stderr) => {
                const text = String(stdout || '').trim() || String(stderr || '').trim();
                if (done) done(error, text);
                else say(`${command.tool}: ${panel.reply(text, error)}`);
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
    say(`running ${command.tool} ...`);
    run(command);
}

function menuOrValue(v, list) {
    if (typeof v === 'number' || /^\d+$/.test(String(v))) {
        const picked = cli.pick(v, list, 'auto');
        return picked === 'auto' ? '' : picked;
    }
    const text = cli.unquote(v);
    return text === 'auto' ? '' : text;
}

maxAPI.addHandler('tool', (v) => {
    settings.tool = cli.pick(v, TOOLS, TOOLS[0]);
    ready();
});
maxAPI.addHandler('source', (v) => { settings.source = cli.parseIndex(v, settings.source); });
maxAPI.addHandler('target', (v) => { settings.target = cli.parseIndex(v, settings.target); });
maxAPI.addHandler('slot', (v) => { settings.slot = cli.parseIndex(v, settings.slot); });
maxAPI.addHandler('key', (v) => { settings.key = menuOrValue(v, KEYS); });
maxAPI.addHandler('scale', (v) => { settings.scale = menuOrValue(v, SCALES); });
maxAPI.addHandler('progression', (v) => { settings.progression = menuOrValue(v, PROGRESSIONS); });
maxAPI.addHandler('clips', (v) => { settings.clips = menuOrValue(v, CLIPS_PRESETS); });
maxAPI.addHandler('time-signature', (v) => {
    settings.timeSignature = menuOrValue(v, TIME_SIGNATURES);
});
maxAPI.addHandler('style', (v) => { settings.style = menuOrValue(v, DRUM_STYLES); });
// Retained for programmatic/test overrides; users configure via User Library or
// ~/.humppa/device.json instead of typing paths in Live.
maxAPI.addHandler('humppa', (v) => { settings.humppa = cli.unquote(v); });
maxAPI.addHandler('ableton', (v) => { settings.ableton = cli.unquote(v); });
maxAPI.addHandler('imagine', (v) => { settings.imagine = cli.unquote(v); });
maxAPI.addHandler('python', (v) => {
    settings.python = cli.unquote(v);
    cli.invalidate('python');
});
maxAPI.addHandler('uv', (v) => {
    settings.uv = cli.unquote(v);
    cli.invalidate('uv');
});
maxAPI.addHandler('write', write);
maxAPI.addHandler('launch', (v) => { settings.launch = Number(v) === 1; });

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
        return 'pick clips (or auto for source:1 -> target:slot), then WRITE';
    }
    if (tool.indexOf('ableton') === 0) {
        return 'WRITE writes into the target track and slot, matching the set';
    }
    return 'WRITE generates a file in the imagine folder; it does not write a clip';
}

function advice(chosen) {
    const tool = String(chosen.tool);
    const needs = engineOf(tool);
    if (!String(chosen[needs] || '').trim()) {
        return `no ${needs} folder found: link it in User Library or ~/.humppa/device.json`;
    }
    return nextStep(tool);
}

let startupTimer = null;

function ready() {
    if (startupTimer) {
        clearTimeout(startupTimer);
        startupTimer = null;
    }
    redraw();
    say(`${settings.tool}: ${advice(settings)}`);
}

let tracks = [];

function populateTrackMenus(list) {
    const items = list.map((t) => `${t.index + 1} ${t.name}`);
    if (!items.length) return;
    maxAPI.outlet('tracks', 'clear');
    items.forEach((item) => maxAPI.outlet('tracks', 'append', item));
    const srcIdx = Math.max(0, Math.min(settings.source - 1, items.length - 1));
    maxAPI.outlet('tracks', 'set', srcIdx);

    const targetItems = [...items, `${items.length + 1} (new track)`];
    maxAPI.outlet('target-tracks', 'clear');
    targetItems.forEach((item) => maxAPI.outlet('target-tracks', 'append', item));
    const tgtIdx = Math.max(0, Math.min(settings.target - 1, targetItems.length - 1));
    maxAPI.outlet('target-tracks', 'set', tgtIdx);
}

// Reading the set is humppa's job whichever tool is picked, so without the
// package there is nothing to read it with and the advice is all there is.
function refresh() {
    ready();
    const cwd = cli.expand(settings.humppa);
    if (!fs.existsSync(path.join(cwd, HUMPPA_MARKER))) return;
    run({ tool: 'humppa: read', args: ['-m', 'humppa', 'live', '--list', '--json'], cwd },
        (error, text) => {
            let data;
            try {
                data = JSON.parse(text.split('\n').pop());
            } catch {
                data = { error: 'could not read the set' };
            }
            if (!data.ok) {
                say(data.error || 'could not read the set');
                return;
            }
            tracks = data.tracks;
            populateTrackMenus(tracks);
            say(`read the set: ${tracks.length} tracks`);
        });
}

maxAPI.addHandler('refresh', refresh);
// the patcher sends this when the set opens or Node finishes loading
maxAPI.addHandler('load', ready);

startupTimer = setTimeout(ready, 1500);
if (startupTimer.unref) startupTimer.unref();

module.exports = {
    commandFor,
    advice,
    view,
    TOOLS,
    KEYS,
    SCALES,
    PROGRESSIONS,
    TIME_SIGNATURES,
    DRUM_STYLES,
    CLIPS_PRESETS,
    state: () => {
        const resolved = cli.state();
        return { settings, resolvedPython: resolved.python,
            resolvedUv: resolved.uv };
    },
};

// Humppa, Max for Live front panel.
// The arranging itself is the tested Python package; this file only collects the
// menu choices, runs `python3 -m humppa live ...` and reports what came back.
const maxAPI = require('max-api');
const { execFile } = require('child_process');
const fs = require('fs');
const path = require('path');
const panel = require('./panel.js');
const cli = require('./cli.js');

const say = panel.log((...args) => maxAPI.outlet(...args));

// 'band' arranges every part in one press; the rest write one part each.
const ROLES = ['band', 'bass', 'rhythm', 'harmony', 'melody', 'drums'];
// Like the styles, the menu opens on auto: the role brings its own instrument.
const INSTRUMENTS = ['auto', 'electric-guitar', 'acoustic-guitar', 'electric-bass',
    'drum-kit', 'percussion', 'piano', 'electric-piano', 'organ',
    'strings', 'brass'];
// The menu in make_device.py sends the index of the item, so this list is the
// menu's list, in the menu's order, "auto" first. A style of '' means the part
// picks its own, which is what auto is.
const STYLES = ['auto', 'heavy', 'sparse', 'stabs', 'strummed', 'picked',
    'driving', 'walking', 'rock', 'halftime', 'busy', 'shaker', 'tambourine',
    'comp', 'broken', 'pad', 'swell', 'line', 'queen', 'offbeat', 'stab'];
// How tightly the band plays: flat is every bar the same, sections plays a loud
// one tight and a quiet one loose. The menu sends the index, so this is the
// menu's list in the menu's order.
const FEELS = ['flat', 'sections'];
// Harmonic exploration levels: off is the plain pool, the rest widen it and
// change the scoring. The menu sends the index, so this is the menu's list.
const EXPLORES = ['off', 'mild', 'adventurous', 'wild'];

const DEFAULT_FOLDER = '~/Music/Ableton/User Library/humppa';
const MARKER = path.join('humppa', '__main__.py');

const settings = {
    folder: DEFAULT_FOLDER,
    python: 'python3',
    source: 1,
    role: 'band',
    instrument: '',
    style: '',
    feel: 'flat',
    explore: '',
    target: 2,
    slot: 1,
    launch: false,
};

let explicitFolder = false;

function folderPath() {
    if (explicitFolder) return cli.expand(settings.folder);
    return cli.findFolder('humppa', __dirname, MARKER, [DEFAULT_FOLDER]);
}

let running = false;
const pending = [];

function run(args, done) {
    // Only one python helper can own the AbletonOSC reply port (11001) at a
    // time. Defer overlapping calls (e.g. the startup refresh firing while a
    // write is still in flight) until the active one finishes.
    if (running) {
        pending.push([args, done]);
        return;
    }
    running = true;
    const finish = () => {
        running = false;
        const next = pending.shift();
        if (next) run(next[0], next[1]);
    };
    withPython((python) => runWith(python, args, done, finish), finish);
}

function withPython(work, onFail) {
    cli.resolveBinary('python', settings.python,
        cli.pythonCandidates(settings.python),
        (found) => {
            if (!found) {
                say('no python 3.10+ found: install python3 (or uv python install 3.12)');
                if (onFail) onFail();
                return;
            }
            work(found);
        });
}

function runWith(python, args, done, finish) {
    execFile(python, args, { cwd: folderPath(), timeout: 180000 },
        (error, stdout, stderr) => {
            try {
                const text = String(stdout || '').trim();
                if (!text) {
                    const why = String(stderr || (error && error.message) || 'no output')
                        .split('\n')[0];
                    say(`python failed: ${why}`);
                    return;
                }
                let data;
                try {
                    data = JSON.parse(text.split('\n').pop());
                } catch {
                    say('could not read the answer from python');
                    return;
                }
                done(data);
            } finally {
                if (finish) finish();
            }
        });
}

// The set as last read, so the panel keeps both track menus in sync with Live.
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

function refresh() {
    run(['-m', 'humppa', 'live', '--list', '--json'], (data) => {
        if (!data.ok) {
            say(data.error || 'cannot read the Live set');
            return;
        }
        tracks = data.tracks;
        populateTrackMenus(tracks);
        const metre = data.signature.join('/');
        say(`Live: ${data.tempo} bpm ${metre}, ${tracks.length} tracks`);
    });
}

function write() {
    const args = ['-m', 'humppa', 'live',
        '--role', settings.role,
        '--from-track', String(settings.source),
        '--to-track', String(settings.target),
        '--slot', String(settings.slot),
        '--next-slot',
        '--json'];
    // a band has its own instruments and styles, so the fields do not apply
    if (settings.role !== 'band') {
        if (settings.instrument) args.push('--instrument', settings.instrument);
        if (settings.style) args.push('--style', settings.style);
    }
    if (settings.feel) args.push('--feel', settings.feel);
    if (settings.explore) args.push('--explore', settings.explore);
    if (settings.launch) args.push('--fire');
    say(`writing ${settings.role} ...`);
    run(args, (data) => say(panel.outcome(data)));
}

// What to do next, said in the panel: the first thing that would stop a press.
// Only the folder is checked here, on the disk. The interpreter is not: nothing
// has been probed when the set opens, so deciding it here would say "no python3"
// on every open. `withPython` probes and reports it when a press actually runs.
function advice(overrideDir) {
    const resolved = overrideDir ? cli.expand(overrideDir) : folderPath();
    const main = path.join(resolved, MARKER);
    if (!fs.existsSync(main)) {
        return `no humppa/ in ${resolved}: put the package in `
            + `${DEFAULT_FOLDER} (or ~/.humppa/device.json)`;
    }
    return '';
}

let startupTimer = null;

function load() {
    if (startupTimer) {
        clearTimeout(startupTimer);
        startupTimer = null;
    }
    const problem = advice();
    if (problem) say(problem);
    else refresh();
}

maxAPI.addHandler('load', load);
maxAPI.addHandler('refresh', refresh);
maxAPI.addHandler('write', write);
maxAPI.addHandler('launch', (v) => { settings.launch = Number(v) === 1; });
// Both track menus send their text, e.g. "3 Keys" or "5 (new track)".
maxAPI.addHandler('source', (v) => {
    settings.source = cli.parseIndex(v, settings.source);
});
maxAPI.addHandler('target', (v) => {
    settings.target = cli.parseIndex(v, settings.target);
});
maxAPI.addHandler('slot', (v) => {
    settings.slot = cli.parseIndex(v, settings.slot);
});
maxAPI.addHandler('role', (v) => { settings.role = cli.pick(v, ROLES, settings.role); });
maxAPI.addHandler('instrument', (v) => {
    const name = cli.pick(v, INSTRUMENTS, 'auto');
    settings.instrument = name === 'auto' ? '' : name;
});
function styleName(value) {
    const name = cli.pick(value, STYLES, 'auto');
    return name === 'auto' ? '' : name;      // auto means "the part decides"
}
maxAPI.addHandler('style', (v) => { settings.style = styleName(v); });
maxAPI.addHandler('feel', (v) => { settings.feel = cli.pick(v, FEELS, 'flat'); });
maxAPI.addHandler('explore', (v) => {
    const name = cli.pick(v, EXPLORES, 'off');
    settings.explore = name === 'off' ? '' : name;
});
// Retained for programmatic/test overrides; users never have to type these.
maxAPI.addHandler('folder', (v) => {
    settings.folder = cli.unquote(v);
    explicitFolder = true;
});
maxAPI.addHandler('python', (v) => {
    settings.python = cli.unquote(v);
    cli.invalidate('python');
});

// Fallback if Live's loadend arrives before this timer; cancelled when load runs.
startupTimer = setTimeout(load, 1500);
if (startupTimer.unref) startupTimer.unref();

module.exports = { advice, folderPath, settings };

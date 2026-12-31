// Humppa, Max for Live front panel.
// The arranging itself is the tested Python package; this file only collects the
// choices, runs `python3 -m humppa live ...` and reports what came back.
const maxAPI = require('max-api');
const { execFile } = require('child_process');
const fs = require('fs');
const os = require('os');
const path = require('path');
const panel = require('./panel.js');

const say = panel.log((...args) => maxAPI.outlet(...args));

// 'band' arranges every part in one press; the rest write one part each.
const ROLES = ['band', 'bass', 'rhythm', 'harmony', 'melody', 'drums'];
const INSTRUMENTS = ['electric-guitar', 'acoustic-guitar', 'electric-bass',
    'drum-kit', 'percussion', 'piano', 'electric-piano', 'organ',
    'strings', 'brass'];
// The menu in make_device.py sends the index of the item, so this list is the
// menu's list, in the menu's order, "auto" first. A style of '' means the part
// picks its own, which is what auto is.
const STYLES = ['auto', 'heavy', 'sparse', 'stabs', 'strummed', 'picked',
    'driving', 'walking', 'rock', 'halftime', 'busy', 'shaker', 'tambourine',
    'comp', 'broken', 'pad', 'swell', 'line', 'queen'];
// How tightly the band plays: flat is every bar the same, sections plays a loud
// one tight and a quiet one loose. The menu sends the index, so this is the
// menu's list in the menu's order.
const FEELS = ['flat', 'sections'];
// Live is launched from the Dock and has no shell PATH, so python3 often is not
// on it. Try the field first, then the usual places, then remember what worked.
const CANDIDATES = ['/opt/homebrew/bin/python3', '/usr/local/bin/python3',
    '/usr/bin/python3', 'python3'];
let resolved = null;

const settings = {
    folder: '~/Music/Ableton/User Library/humppa',
    python: 'python3',
    source: 1,
    role: 'band',
    instrument: '',
    style: '',
    feel: 'flat',
    target: 2,
    slot: 1,
};

function unquote(value) {
    const text = String(value);
    return text.length >= 2 && text[0] === '"' && text[text.length - 1] === '"'
        ? text.slice(1, -1) : text;
}

function folderPath() {
    const f = unquote(settings.folder);
    return f.startsWith('~') ? os.homedir() + f.slice(1) : f;
}

function pick(value, list, fallback) {
    if (typeof value === 'number' || /^\d+$/.test(String(value))) {
        const index = Number(value);
        if (index >= 0 && index < list.length) return list[index];
        return fallback;
    }
    return list.indexOf(String(value)) >= 0 ? String(value) : fallback;
}

function probe(candidates, done) {
    if (!candidates.length) {
        done(null);
        return;
    }
    execFile(candidates[0],
        ['-c', 'import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)'],
        { timeout: 15000 },
        (error) => {
            if (error) probe(candidates.slice(1), done);
            else done(candidates[0]);
        });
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
    if (resolved) {
        work(resolved);
        return;
    }
    probe([settings.python, ...CANDIDATES.filter((c) => c !== settings.python)],
        (found) => {
            if (!found) {
                say('no python3 found: set the python field');
                if (onFail) onFail();
                return;
            }
            resolved = found;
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
                    say('python failed: ' + why);
                    return;
                }
                let data;
                try {
                    data = JSON.parse(text.split('\n').pop());
                } catch (err) {
                    say('could not read the answer from python');
                    return;
                }
                done(data);
            } finally {
                if (finish) finish();
            }
        });
}

// The set as last read, so the panel can name the track the number points at.
let tracks = [];

function nameTarget() {
    maxAPI.outlet('target-name', panel.targetName(tracks, settings.target));
}

function refresh() {
    run(['-m', 'humppa', 'live', '--list', '--json'], (data) => {
        if (!data.ok) {
            say(data.error || 'cannot read the Live set');
            return;
        }
        const items = data.tracks.map((t) => (t.index + 1) + ' ' + t.name);
        if (items.length) {
            maxAPI.outlet('tracks', 'clear');
            items.forEach((item) => maxAPI.outlet('tracks', 'append', item));
            // refilling a menu puts it back on its first item
            maxAPI.outlet('tracks', 'set', settings.source - 1);
        }
        tracks = data.tracks;
        nameTarget();
        const where = data.tempo + ' bpm ' + data.signature.join('/') + ', ' +
            data.tracks.length + ' tracks';
        say('Live: ' + where);
    });
}

function bandLine(data) {
    // one press, every part: say what landed where, in one line
    const parts = (data.parts || []).map((p) => p.role + ' ' + p.notes);
    const tracks = (data.written || []).map((w) => w.track);
    const where = tracks.length
        ? ' -> tracks ' + tracks[0] + (tracks.length > 1 ? '-' + tracks[tracks.length - 1] : '')
        : '';
    const clashes = (data.clashes || []).length;
    return 'band: ' + parts.join(', ') + where +
        (clashes ? ', ' + clashes + ' clashes' : ', nothing clashes');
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
    say('writing ' + settings.role + ' ...');
    run(args, (data) => {
        if (!data.ok) {
            say('failed: ' + (data.error || 'unknown'));
            return;
        }
        if (data.role === 'band') {
            say(bandLine(data));
            return;
        }
        const line = data.role + ': ' + data.notes + ' notes, ' +
            data.problems.length + ' fingering, ' + data.clashes.length + ' clashes';
        say(data.written
            ? line + ' -> track ' + data.written.track + ' slot ' + data.written.slot
            : line);
    });
}

// What to do next, said in the panel: the first thing that would stop a press.
// Only the folder is checked here, on the disk. The interpreter is not: nothing
// has been probed when the set opens, so deciding it here would say "no python3"
// on every open. `withPython` probes and reports it when a press actually runs.
function advice() {
    const main = path.join(folderPath(), 'humppa', '__main__.py');
    if (!fs.existsSync(main)) {
        return 'no humppa/ in ' + folderPath() + ': unzip the package there, or '
            + 'set the folder';
    }
    return '';
}

function load() {
    const problem = advice();
    if (problem) say(problem);
    else refresh();
}

maxAPI.addHandler('load', load);
maxAPI.addHandler('refresh', refresh);
maxAPI.addHandler('write', write);
// the menu sends its text, "3 Keys": the track number is what it starts with
maxAPI.addHandler('source', (v) => {
    settings.source = parseInt(v, 10) || settings.source;
});
maxAPI.addHandler('target', (v) => {
    settings.target = Number(v) || settings.target;
    nameTarget();
});
maxAPI.addHandler('slot', (v) => { settings.slot = Number(v) || settings.slot; });
maxAPI.addHandler('role', (v) => { settings.role = pick(v, ROLES, settings.role); });
maxAPI.addHandler('instrument', (v) => {
    settings.instrument = pick(v, INSTRUMENTS, settings.instrument);
});
function styleName(value) {
    const name = pick(value, STYLES, 'auto');
    return name === 'auto' ? '' : name;      // auto means "the part decides"
}
maxAPI.addHandler('style', (v) => { settings.style = styleName(v); });
maxAPI.addHandler('feel', (v) => { settings.feel = pick(v, FEELS, 'flat'); });
maxAPI.addHandler('folder', (v) => { settings.folder = unquote(v); });
maxAPI.addHandler('python', (v) => { settings.python = unquote(v); resolved = null; });

// The set is not always ready the instant the device loads.
setTimeout(load, 1500);

module.exports = { advice, settings };

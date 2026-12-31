// What both panels say, and how: the three-line log and the target's name.

const LINES = ['status', 'status-2', 'status-3'];

// Newest on top. A line said twice in a row is one line, because opening a set
// asks for the same thing twice.
function log(outlet) {
    const said = [];
    return (text) => {
        const line = String(text);
        if (said[0] === line) return;
        said.unshift(line);
        said.length = Math.min(said.length, LINES.length);
        said.forEach((old, index) => outlet(LINES[index], old));
    };
}

// Tracks are counted from one, the way the Live window counts them. Before the
// set has been read there is nothing to say about any of them.
function targetName(tracks, target) {
    if (!tracks.length) return '';
    const track = tracks[target - 1];
    return track ? track.name : '(new track)';
}

function bandLine(data) {
    // one press, every part: say what landed where, in one line
    const parts = (data.parts || []).map((p) => `${p.role} ${p.notes}`);
    const written = data.written || [];
    const landed = written.map((w) => w.track);
    const last = landed.length > 1 ? `-${landed[landed.length - 1]}` : '';
    const where = landed.length ? ` -> tracks ${landed[0]}${last} slot ${written[0].slot}` : '';
    const take = data.take ? `${data.take}, ` : '';
    const clashes = (data.clashes || []).length;
    const verdict = clashes ? `${clashes} clashes` : 'nothing clashes';
    return `band: ${take}${parts.join(', ')}${where}, ${verdict}`;
}

// One line for what a press did, from the json humppa answers with.
function outcome(data) {
    if (!data.ok) return `failed: ${data.error || 'unknown'}`;
    if (data.role === 'band') return bandLine(data);
    const landed = data.written
        ? ` -> track ${data.written.track} slot ${data.written.slot}` : '';
    return `${data.role}: ${data.notes} notes, ${data.problems.length} fingering, `
        + `${data.clashes.length} clashes${landed}`;
}

// The same for a tool that may answer in json or in words of its own.
function reply(text, error) {
    const lines = text.split('\n');
    try {
        const data = JSON.parse(lines[lines.length - 1]);
        if (typeof data.ok === 'boolean') return outcome(data);
    } catch {
        // not json: what it printed last is the answer
    }
    const said = lines.slice(-3).join(' ');
    return error ? `failed: ${said || error.message}` : said;
}

module.exports = { log, outcome, reply, targetName };

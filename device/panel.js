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

module.exports = { log, targetName };

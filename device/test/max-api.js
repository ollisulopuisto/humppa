// Stand-in for Node for Max, so band.js can be exercised outside Max.
const handlers = {};
const out = [];
module.exports = {
    addHandler(name, fn) { handlers[name] = fn; },
    outlet(...args) { out.push(args); },
    handlers,
    out,
};

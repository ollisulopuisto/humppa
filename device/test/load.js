// Drive band.js the way a set does: open the device and wait, press nothing.
const maxAPI = require('max-api');
const folder = process.argv[2];
require('../band.js');

setTimeout(() => {
    maxAPI.handlers.folder(folder);
    maxAPI.handlers.load();
}, 300);

setTimeout(() => {
    console.log(JSON.stringify(maxAPI.out));
    process.exit(0);
}, 6000);

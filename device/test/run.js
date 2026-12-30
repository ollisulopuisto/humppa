// Drive band.js the way the device would: set the fields, press WRITE.
const maxAPI = require('max-api');
const folder = process.argv[2];
const role = Number(process.argv[3] || 1);   // 0 is band, 1 is bass
require('../band.js');

setTimeout(() => {
    maxAPI.handlers.folder(folder);
    maxAPI.handlers.source(1);
    maxAPI.handlers.role(role);
    maxAPI.handlers.target(2);
    maxAPI.handlers.slot(1);
    maxAPI.handlers.write();
}, 300);

setTimeout(() => {
    console.log(JSON.stringify(maxAPI.out));
    process.exit(0);
}, 9000);

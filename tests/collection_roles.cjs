// Directory of a role of this repository.
const path = require('node:path');

exports.observabilityRole = (role) => path.join(__dirname, '..', 'roles', role);

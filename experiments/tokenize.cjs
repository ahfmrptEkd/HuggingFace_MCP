const { getEncoding } = require("js-tiktoken");
const enc = getEncoding("o200k_base");
const inputs = JSON.parse(require("fs").readFileSync(0, "utf8"));
console.log(JSON.stringify(inputs.map(text => enc.encode(text).length)));

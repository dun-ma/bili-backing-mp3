import {readFileSync as read,writeFileSync,mkdirSync} from 'node:fs';
const assets=Object.fromEntries([['/','index.html','text/html; charset=utf-8'],['/app.js','app.js','application/javascript'],['/encode.js','encode.js','application/javascript'],['/lame.js','node_modules/lamejs/lame.min.js','application/javascript'],['/LICENSE-lamejs','node_modules/lamejs/LICENSE','text/plain']].map(([path,file,mime])=>[path,[read(file,'utf8'),mime]]));
mkdirSync('dist/server',{recursive:true});
writeFileSync('dist/server/index.js','const assets='+JSON.stringify(assets)+';\n'+read('worker.mjs','utf8'));

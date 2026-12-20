const fs = require('node:fs');
const path = require('node:path');
const dir = path.resolve(__dirname, '..');
const glb = fs.readFileSync(path.join(dir, 'outputs', 'silvergrass.glb'));
const source = fs.readFileSync(path.join(__dirname, 'index.html'), 'utf8');
const embed = '<script id="embedded-glb" type="application/octet-stream">' + glb.toString('base64') + '</script>';
const html = source.replace('<script>\n\'use strict\';', embed + '<script>\n\'use strict\';')
  .replace("let r=await fetch(location.protocol==='file:'?'../outputs/silvergrass.glb':'/silvergrass.glb');if(!r.ok)throw Error('HTTP '+r.status);load(await r.arrayBuffer());",
  "let raw=atob(document.getElementById('embedded-glb').textContent);let bytes=new Uint8Array(raw.length);for(let i=0;i<raw.length;i++)bytes[i]=raw.charCodeAt(i);load(bytes.buffer);document.querySelector('a[download]').href=URL.createObjectURL(new Blob([bytes],{type:'model/gltf-binary'}));");
if (!html.includes('let raw=atob')) throw Error('Embedded model loader not installed');
fs.writeFileSync(path.join(dir,'outputs','silvergrass_preview.html'), html);
console.log('Offline preview generated');

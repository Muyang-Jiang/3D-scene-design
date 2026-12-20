const http = require('node:http');
const fs = require('node:fs');
const path = require('node:path');
const port = Number(process.env.PORT || 8765);
const routes = {
  '/': [path.join(__dirname, 'index.html'), 'text/html; charset=utf-8'],
  '/silvergrass.glb': [path.join(__dirname, '../outputs/silvergrass.glb'), 'model/gltf-binary']
};
http.createServer((req, res) => {
  const route = routes[new URL(req.url, 'http://localhost').pathname];
  if (!route || !fs.existsSync(route[0])) { res.writeHead(404); res.end('Not found'); return; }
  res.writeHead(200, {'Content-Type': route[1], 'Content-Length': fs.statSync(route[0]).size, 'Cache-Control': 'no-cache'});
  if (req.method === 'HEAD') { res.end(); return; }
  fs.createReadStream(route[0]).pipe(res);
}).listen(port, '127.0.0.1', () => console.log('Silvergrass: http://127.0.0.1:' + port + '/'));

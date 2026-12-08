#!/usr/bin/env node
/* Uruchamia KryptoPortfel (aplikacja + konta + Binance). Użycie: node serve.js [port] */
process.env.KP_START = '1';
require('./server/index.js');

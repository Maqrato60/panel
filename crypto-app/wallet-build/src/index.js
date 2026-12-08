/* KryptoPortfel – warstwa kryptograficzna portfela.
 * Wszystkie operacje na kluczach korzystają z audytowanych bibliotek:
 *   @scure/bip39, @scure/bip32, @scure/btc-signer (Paul Miller, audyty zewnętrzne), ethers v6.
 * Klucze prywatne nigdy nie opuszczają tego modułu – na zewnątrz wychodzą tylko
 * adresy i podpisane transakcje.
 * Budowanie: npm install && npm run build  → ../js/vendor/wallet-lib.js */
import { generateMnemonic, validateMnemonic, mnemonicToSeedSync } from '@scure/bip39';
import { wordlist } from '@scure/bip39/wordlists/english.js';
import { HDKey } from '@scure/bip32';
import * as btc from '@scure/btc-signer';
import {
  HDNodeWallet, JsonRpcProvider, formatEther, parseEther, isAddress, getAddress,
} from 'ethers';

const EVM_PATH = "m/44'/60'/0'/0/0";
const btcNet = (testnet) => (testnet ? btc.TEST_NETWORK : btc.NETWORK);
const btcPath = (testnet) => (testnet ? "m/84'/1'/0'/0/0" : "m/84'/0'/0'/0/0");

export const normalizeMnemonic = (m) => String(m || '').trim().toLowerCase().split(/\s+/).join(' ');
export const newMnemonic = () => generateMnemonic(wordlist, 128); // 12 słów, losowość z crypto.getRandomValues
export const isValidMnemonic = (m) => validateMnemonic(normalizeMnemonic(m), wordlist);
export const isWord = (w) => wordlist.includes(String(w || '').trim().toLowerCase());

function btcKey(mnemonic, testnet) {
  const root = HDKey.fromMasterSeed(mnemonicToSeedSync(normalizeMnemonic(mnemonic)));
  return root.derive(btcPath(testnet));
}
function evmWallet(mnemonic) {
  return HDNodeWallet.fromPhrase(normalizeMnemonic(mnemonic), undefined, EVM_PATH);
}

/** Adresy publiczne portfela (BTC native SegWit + jeden adres EVM dla ETH i BNB). */
export function deriveAddresses(mnemonic, testnet) {
  const k = btcKey(mnemonic, testnet);
  return {
    btc: btc.p2wpkh(k.publicKey, btcNet(testnet)).address,
    btcPath: btcPath(testnet),
    evm: evmWallet(mnemonic).address,
    evmPath: EVM_PATH,
  };
}

/* ---------------- Bitcoin ---------------- */
export function isValidBtcAddress(addr, testnet) {
  try {
    btc.Address(btcNet(testnet)).decode(String(addr || '').trim());
    return true;
  } catch {
    return false;
  }
}

/**
 * Buduje (i opcjonalnie podpisuje) transakcję BTC.
 * utxos: [{ txid, vout, value }] z mempool.space; amountSats, feeRate w sat/vB.
 * sendAll: wysyła całe saldo minus opłata.
 */
export function buildBtcTx({ mnemonic, fromAddress, testnet, utxos, to, amountSats, feeRate, sendAll, sign }) {
  const net = btcNet(testnet);
  // Do samego szacowania wystarczy adres; do podpisu potrzebna jest fraza (klucz prywatny).
  if (sign && !mnemonic) throw new Error('NO_KEY');
  const k = mnemonic ? btcKey(mnemonic, testnet) : null;
  const pay = k
    ? btc.p2wpkh(k.publicKey, net)
    : { address: fromAddress, script: btc.OutScript.encode(btc.Address(net).decode(fromAddress)) };
  if (k && fromAddress && pay.address !== fromAddress) throw new Error('KEY_MISMATCH');
  to = String(to || '').trim();
  if (!isValidBtcAddress(to, testnet)) throw new Error('BAD_ADDRESS');
  if (to === pay.address) throw new Error('SELF_SEND');
  const fee = BigInt(Math.max(1, Math.ceil(Number(feeRate))));
  const inputs = utxos.map((u) => ({
    txid: u.txid, index: u.vout, witnessUtxo: { script: pay.script, amount: BigInt(u.value) },
  }));
  const opts = { feePerByte: fee, bip69: true, createTx: true, network: net };
  const sel = sendAll
    ? btc.selectUTXO(inputs, [], 'all', { ...opts, changeAddress: to })
    : btc.selectUTXO(inputs, [{ address: to, amount: BigInt(Math.round(amountSats)) }], 'default', { ...opts, changeAddress: pay.address });
  if (!sel) throw new Error('INSUFFICIENT');
  const toAmount = sel.outputs.filter((o) => o.address === to).reduce((s, o) => s + o.amount, 0n);
  const res = { fee: Number(sel.fee), amount: Number(toAmount), change: !!sel.change && !sendAll, inputs: sel.inputs.length };
  if (sign) {
    sel.tx.sign(k.privateKey);
    sel.tx.finalize();
    res.hex = sel.tx.hex;
    res.txid = sel.tx.id;
    res.vsize = sel.tx.vsize;
  }
  return res;
}

/* ---------------- Ethereum / BNB Smart Chain ---------------- */
export const isValidEvmAddress = (a) => isAddress(String(a || '').trim());
export const checksumAddress = (a) => getAddress(String(a).trim());
export { formatEther, parseEther };

function provider(rpc, chainId) {
  return new JsonRpcProvider(rpc, chainId, { staticNetwork: true, batchMaxCount: 1 });
}

/** Przygotowuje transakcję: nonce, gaz, opłata maks.; zwraca liczby jako stringi. */
export async function evmPrepare({ rpc, chainId, from, to, amount, sendAll }) {
  to = checksumAddress(to);
  if (to.toLowerCase() === from.toLowerCase()) throw new Error('SELF_SEND');
  const p = provider(rpc, chainId);
  const [balance, feeData, nonce] = await Promise.all([
    p.getBalance(from), p.getFeeData(), p.getTransactionCount(from, 'pending'),
  ]);
  let gasLimit = 21000n;
  try {
    const est = await p.estimateGas({ from, to, value: 0n });
    if (est > gasLimit) gasLimit = (est * 12n) / 10n; // odbiorca to kontrakt – zapas 20%
  } catch { /* zostaje 21000 */ }
  const tx = { to, nonce, gasLimit, chainId };
  let perGas;
  if (feeData.maxFeePerGas != null) {
    tx.type = 2;
    tx.maxFeePerGas = feeData.maxFeePerGas;
    tx.maxPriorityFeePerGas = feeData.maxPriorityFeePerGas ?? 0n;
    perGas = feeData.maxFeePerGas;
  } else {
    tx.type = 0;
    tx.gasPrice = feeData.gasPrice;
    perGas = feeData.gasPrice;
  }
  const maxFee = gasLimit * perGas;
  const value = sendAll ? balance - maxFee : parseEther(String(amount));
  if (value <= 0n || value + maxFee > balance) {
    const e = new Error('INSUFFICIENT');
    e.balance = formatEther(balance);
    e.maxFee = formatEther(maxFee);
    throw e;
  }
  tx.value = value;
  return {
    tx: Object.fromEntries(Object.entries(tx).map(([k, v]) => [k, typeof v === 'bigint' ? v.toString() : v])),
    value: formatEther(value), maxFee: formatEther(maxFee), balance: formatEther(balance),
  };
}

/** Podpisuje i wysyła przygotowaną transakcję. Zwraca hash. */
export async function evmSend({ mnemonic, rpc, chainId, prepared }) {
  const t = prepared.tx;
  const tx = {
    to: t.to, nonce: t.nonce, chainId: t.chainId, type: t.type, gasLimit: BigInt(t.gasLimit), value: BigInt(t.value),
    ...(t.type === 2
      ? { maxFeePerGas: BigInt(t.maxFeePerGas), maxPriorityFeePerGas: BigInt(t.maxPriorityFeePerGas) }
      : { gasPrice: BigInt(t.gasPrice) }),
  };
  const w = evmWallet(mnemonic);
  if (Number(tx.chainId) !== Number(chainId)) throw new Error('CHAIN_MISMATCH');
  const signed = await w.signTransaction(tx);
  const res = await provider(rpc, chainId).broadcastTransaction(signed);
  return res.hash;
}

/** Tylko do testów: podpis bez wysyłania. */
export async function evmSignOnly({ mnemonic, tx }) {
  return evmWallet(mnemonic).signTransaction(tx);
}

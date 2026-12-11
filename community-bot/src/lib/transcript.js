'use strict';
// Generowanie transkryptu kanału jako samodzielnego pliku HTML.
const { AttachmentBuilder } = require('discord.js');

const esc = (s) => String(s ?? '')
  .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
  .replace(/"/g, '&quot;').replace(/'/g, '&#39;');

async function fetchAllMessages(channel, limit = 5000) {
  const out = [];
  let before;
  while (out.length < limit) {
    const batch = await channel.messages.fetch({ limit: 100, before });
    if (!batch.size) break;
    out.push(...batch.values());
    before = batch.last().id;
    if (batch.size < 100) break;
  }
  return out.reverse();
}

function renderContent(msg) {
  let html = esc(msg.content)
    .replace(/\*\*(.+?)\*\*/g, '<b>$1</b>')
    .replace(/`([^`]+)`/g, '<code>$1</code>')
    .replace(/&lt;@!?(\d+)&gt;/g, (_, id) => {
      const u = msg.guild?.members.cache.get(id)?.displayName ?? msg.client.users.cache.get(id)?.username ?? id;
      return `<span class="mention">@${esc(u)}</span>`;
    })
    .replace(/\n/g, '<br>');
  for (const e of msg.embeds) {
    html += `<div class="embed" style="border-color:${e.hexColor ?? '#5865f2'}">`
      + (e.title ? `<div class="et">${esc(e.title)}</div>` : '')
      + (e.description ? `<div>${esc(e.description).replace(/\n/g, '<br>')}</div>` : '')
      + e.fields.map((f) => `<div class="ef"><b>${esc(f.name)}</b><br>${esc(f.value).replace(/\n/g, '<br>')}</div>`).join('')
      + '</div>';
  }
  for (const a of msg.attachments.values()) {
    html += /\.(png|jpe?g|gif|webp)$/i.test(a.name ?? '')
      ? `<div><a href="${esc(a.url)}"><img class="att" src="${esc(a.url)}" alt="${esc(a.name)}"></a></div>`
      : `<div>📎 <a href="${esc(a.url)}">${esc(a.name)}</a></div>`;
  }
  return html;
}

/** Zwraca { attachment, count } z transkryptem kanału. */
async function createTranscript(channel) {
  const messages = await fetchAllMessages(channel);
  const rows = messages.map((m) => `
    <div class="msg">
      <img class="av" src="${esc(m.author.displayAvatarURL({ size: 64 }))}" alt="">
      <div>
        <div><span class="name">${esc(m.member?.displayName ?? m.author.username)}</span>
        ${m.author.bot ? '<span class="bot">BOT</span>' : ''}
        <span class="time">${esc(m.createdAt.toLocaleString('pl-PL'))}</span></div>
        <div class="content">${renderContent(m)}</div>
      </div>
    </div>`).join('');

  const html = `<!DOCTYPE html>
<html lang="pl"><head><meta charset="utf-8"><title>Transkrypt #${esc(channel.name)}</title>
<style>
body{background:#313338;color:#dbdee1;font-family:"gg sans","Segoe UI",Arial,sans-serif;margin:0;padding:24px}
header{border-bottom:1px solid #3f4147;padding-bottom:12px;margin-bottom:16px}
h1{font-size:20px;margin:0;color:#f2f3f5}.sub{color:#949ba4;font-size:13px}
.msg{display:flex;gap:14px;padding:6px 0}.av{width:40px;height:40px;border-radius:50%}
.name{color:#f2f3f5;font-weight:600}.time{color:#949ba4;font-size:12px;margin-left:6px}
.bot{background:#5865f2;color:#fff;font-size:10px;padding:1px 4px;border-radius:3px;margin-left:4px}
.content{line-height:1.4;word-break:break-word}.mention{background:#3c4270;color:#c9cdfb;padding:0 2px;border-radius:3px}
code{background:#2b2d31;padding:1px 4px;border-radius:3px}
.embed{background:#2b2d31;border-left:4px solid;border-radius:4px;padding:8px 12px;margin-top:4px;max-width:520px}
.et{font-weight:600;color:#f2f3f5;margin-bottom:4px}.ef{margin-top:6px}.att{max-width:400px;border-radius:6px;margin-top:4px}
a{color:#00a8fc}
</style></head><body>
<header><h1>#${esc(channel.name)}</h1>
<div class="sub">${esc(channel.guild.name)} · ${messages.length} wiadomości · wygenerowano ${esc(new Date().toLocaleString('pl-PL'))}</div></header>
${rows}
</body></html>`;

  return {
    attachment: new AttachmentBuilder(Buffer.from(html, 'utf8'), { name: `transkrypt-${channel.name}.html` }),
    count: messages.length,
  };
}

module.exports = { createTranscript };

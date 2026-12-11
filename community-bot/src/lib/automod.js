'use strict';
// Wspólne narzędzia dla Anty Link i Anty Reklama.
const { PermissionFlagsBits } = require('discord.js');
const { embed, COLORS, sendLog, tempMessage } = require('./utils');

const handled = new Set();

function isExempt(member, exemptRoles = []) {
  if (!member) return true;
  if (member.permissions.has(PermissionFlagsBits.ManageMessages)) return true;
  return exemptRoles.some((id) => member.roles.cache.has(id));
}

/** Usuwa wiadomość raz (nawet gdy kilka filtrów ją złapie), ostrzega autora i loguje. */
async function punish(message, title, reason) {
  if (handled.has(message.id)) return;
  handled.add(message.id);
  setTimeout(() => handled.delete(message.id), 60e3);

  await message.delete().catch(() => null);
  await tempMessage(message.channel, {
    content: `${message.author}`,
    embeds: [embed(COLORS.error).setDescription(`🚫 ${reason}`)],
  });
  await sendLog(message.guild, embed(COLORS.error).setTitle(title).addFields(
    { name: 'Autor', value: `${message.author} (${message.author.tag})`, inline: true },
    { name: 'Kanał', value: `${message.channel}`, inline: true },
    { name: 'Treść', value: message.content.slice(0, 1000) || '—' },
  ));
}

module.exports = { isExempt, punish };

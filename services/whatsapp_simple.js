/**
 * WhatsApp Simple — Direct API (no puppeteer needed)
 * Uses whatsapp-web.js with minimal setup
 */
const path = require("path");
const { Client, LocalAuth } = require("whatsapp-web.js");

const AUTH_DIR = path.resolve(__dirname, "..", ".wwebjs_auth");
const CHROME_PROFILE = path.resolve(__dirname, "..", ".wwebjs_chrome_profile");

const client = new Client({
    authStrategy: new LocalAuth({ dataPath: AUTH_DIR }),
  puppeteer: {
    headless: true,
    executablePath: "/usr/bin/google-chrome",
    args: [
      "--no-sandbox",
      "--disable-setuid-sandbox",
      "--disable-dev-shm-usage",
      "--disable-gpu",
      "--disable-extensions",
      "--disable-background-networking",
      "--disable-default-apps",
      "--disable-sync",
      "--no-first-run",
      `--user-data-dir=${CHROME_PROFILE}`,
    ],
  },
});

let connected = false;
let qrCode = null;

client.on("qr", (qr) => {
  qrCode = qr;
  console.log(JSON.stringify({ type: "qr", data: qr }));
});

client.on("ready", () => {
  connected = true;
  console.log(JSON.stringify({ type: "ready" }));
});

client.on("authenticated", () => {
  console.log(JSON.stringify({ type: "authenticated" }));
});

client.on("auth_failure", (msg) => {
  console.log(JSON.stringify({ type: "error", data: msg }));
});

client.on("disconnected", () => {
  connected = false;
  console.log(JSON.stringify({ type: "disconnected" }));
});

client.on("message", async (msg) => {
  try {
    // Skip status broadcasts or empty bodies
    if (msg.isStatus || !msg.body) return;

    const isGroup = msg.from.endsWith("@g.us");
    let senderName = "";

    try {
      const contact = await msg.getContact();
      senderName = contact.name || contact.pushname || contact.shortName || "";
    } catch (_) {}

    if (!senderName) {
      senderName =
        msg._data?.notifyName ||
        (isGroup ? "Group Member" : msg.from.replace("@c.us", ""));
    }

    let groupName = "";
    if (isGroup) {
      try {
        const chat = await msg.getChat();
        groupName = chat.name || "WhatsApp Group";
      } catch (_) {}
    }

    console.log(
      JSON.stringify({
        type: "message",
        data: {
          from: msg.from,
          sender_name: senderName,
          group_name: groupName,
          body: msg.body,
          is_group: isGroup,
          timestamp: msg.timestamp || Math.floor(Date.now() / 1000),
        },
      }),
    );
  } catch (e) {
    console.error("Incoming message parse error:", e);
  }
});

// Handle stdin commands
process.stdin.setEncoding("utf8");
let buffer = "";

process.stdin.on("data", async (chunk) => {
  buffer += chunk;
  const lines = buffer.split("\n");
  buffer = lines.pop();

  for (const line of lines) {
    if (!line.trim()) continue;
    try {
      const cmd = JSON.parse(line.trim());
      await handleCommand(cmd);
    } catch (e) {
      console.log(JSON.stringify({ type: "error", data: e.message }));
    }
  }
});

async function handleCommand(cmd) {
  const action = cmd.action;

  if (action === "send_message") {
    try {
      let chatId = (cmd.phone || "").trim();
      if (!chatId.includes("@")) {
        const digits = chatId.replace(/[^\d]/g, "");
        chatId = `${digits}@c.us`;
      }
      const result = await client.sendMessage(chatId, cmd.message);
      console.log(
        JSON.stringify({
          type: "result",
          data: { success: true, id: result.id?._serialized || result.id },
        }),
      );
    } catch (e) {
      console.log(
        JSON.stringify({
          type: "result",
          data: { success: false, error: e.message },
        }),
      );
    }
  } else if (action === "get_contacts") {
    try {
      let contacts = [];
      if (client.pupPage) {
        try {
          contacts = await client.pupPage.evaluate(() => {
            try {
              const collections = window.require("WAWebCollections");
              const raw = collections.Contact.getModelsArray();
              return raw
                .filter((c) => !c.isGroup && (c.name || c.pushname || c.formattedName))
                .slice(0, 3000)
                .map((c) => ({
                  id: c.id?._serialized || c.id?.user || "",
                  name: c.name || c.pushname || c.formattedName || c.shortName || "",
                  pushname: c.pushname || "",
                  number: c.id?.user || (c.number || "").replace(/[^\d]/g, ""),
                  isMyContact: Boolean(c.isMyContact),
                }))
                .filter((c) => c.name || c.number);
            } catch (_) {
              return [];
            }
          });
        } catch (e) {
          console.error("Direct evaluate contacts error:", e.message);
        }
      }

      // Fallback: Extract contacts from active chats
      if (!contacts || contacts.length === 0) {
        try {
          if (client.pupPage) {
            contacts = await client.pupPage.evaluate(() => {
              try {
                const collections = window.require("WAWebCollections");
                const raw = collections.Chat.getModelsArray();
                return raw
                  .map((c) => ({
                    id: c.id?._serialized || c.id?.user || "",
                    name: c.formattedTitle || c.name || (c.contact && (c.contact.name || c.contact.pushname)) || "",
                    number: (c.id?.user || "").replace(/[^\d]/g, ""),
                    isMyContact: !c.isGroup,
                  }))
                  .filter((c) => c.name || c.number);
              } catch (_) {
                return [];
              }
            });
          }
        } catch (e) {
          console.error("Chats fallback contacts error:", e.message);
        }
      }

      console.log(
        JSON.stringify({ type: "result", data: { contacts: contacts || [] } }),
      );
    } catch (e) {
      console.log(JSON.stringify({ type: "result", data: { contacts: [] } }));
    }
  } else if (action === "get_chats") {
    try {
      let chats = [];
      if (client.pupPage) {
        try {
          chats = await client.pupPage.evaluate(() => {
            try {
              const collections = window.require("WAWebCollections");
              const raw = collections.Chat.getModelsArray();
              return raw.map((c) => ({
                id: c.id?._serialized || c.id?.user || "",
                name: c.formattedTitle || c.name || (c.contact && (c.contact.name || c.contact.pushname)) || "",
                number: (c.id?.user || "").replace(/[^\d]/g, ""),
                isGroup: Boolean(c.isGroup),
                unreadCount: c.unreadCount || 0,
              })).filter((c) => c.name || c.id);
            } catch (_) {
              return [];
            }
          });
        } catch (e) {
          console.error("Direct evaluate chats error:", e.message);
        }
      }
      console.log(JSON.stringify({ type: "result", data: { chats: chats || [] } }));
    } catch (e) {
      console.log(JSON.stringify({ type: "result", data: { chats: [] } }));
    }
  } else if (action === "stop") {
    await client.destroy();
    process.exit(0);
  }
}

// Start client
console.log(JSON.stringify({ type: "starting" }));
client.initialize().catch((e) => {
  console.log(JSON.stringify({ type: "error", data: e.message }));
  process.exit(1);
});

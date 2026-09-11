/**
 * WhatsApp Simple — Direct API (no puppeteer needed)
 * Uses whatsapp-web.js with minimal setup
 */
const { Client, LocalAuth } = require("whatsapp-web.js");

const client = new Client({
  authStrategy: new LocalAuth({ dataPath: "./.wwebjs_auth" }),
  puppeteer: {
    headless: true,
    executablePath: "/usr/bin/google-chrome",
    args: [
      "--no-sandbox",
      "--disable-setuid-sandbox",
      "--disable-dev-shm-usage",
      "--disable-gpu",
      "--disable-extensions",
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
      try {
        const rawContacts = await client.getContacts();
        if (rawContacts && rawContacts.length > 0) {
          contacts = rawContacts.map((c) => ({
            id: c.id?._serialized || c.id,
            name: c.name || c.pushname || "",
            number: c.number || (c.id?.user || ""),
            isMyContact: c.isMyContact,
          })).filter(c => c.name || c.number);
        }
      } catch (e) {
        console.error("getContacts error:", e.message);
      }

      // Fallback: Extract contacts from active chats
      if (contacts.length === 0) {
        try {
          const chats = await client.getChats();
          contacts = (chats || []).map((c) => ({
            id: c.id?._serialized || c.id,
            name: c.name || (c.id?.user || ""),
            number: (c.id?.user || "").replace(/[^\d]/g, ""),
            isMyContact: !c.isGroup,
          })).filter(c => c.name || c.number);
        } catch (e) {
          console.error("getChats fallback error:", e.message);
        }
      }

      console.log(
        JSON.stringify({ type: "result", data: { contacts: contacts } }),
      );
    } catch (e) {
      console.log(JSON.stringify({ type: "result", data: { contacts: [] } }));
    }
  } else if (action === "get_chats") {
    try {
      let chats = await client.getChats();
      if (!chats || chats.length === 0) {
        await new Promise(r => setTimeout(r, 1500));
        chats = await client.getChats();
      }
      const result = (chats || []).map((c) => ({
        id: c.id?._serialized || c.id,
        name: c.name || (c.id?.user || ""),
        isGroup: c.isGroup,
        unreadCount: c.unreadCount || 0,
      }));
      console.log(JSON.stringify({ type: "result", data: { chats: result } }));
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

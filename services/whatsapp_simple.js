/**
 * WhatsApp Simple — Direct API (no puppeteer needed)
 * Uses whatsapp-web.js with minimal setup
 */
const { Client, LocalAuth } = require('whatsapp-web.js');

const client = new Client({
    authStrategy: new LocalAuth({ dataPath: './.wwebjs_auth' }),
    puppeteer: {
        headless: true,
        executablePath: '/usr/bin/google-chrome',
        args: [
            '--no-sandbox',
            '--disable-setuid-sandbox',
            '--disable-dev-shm-usage',
            '--disable-gpu',
            '--disable-extensions'
        ]
    }
});

let connected = false;
let qrCode = null;

client.on('qr', (qr) => {
    qrCode = qr;
    console.log(JSON.stringify({ type: 'qr', data: qr }));
});

client.on('ready', () => {
    connected = true;
    console.log(JSON.stringify({ type: 'ready' }));
});

client.on('authenticated', () => {
    console.log(JSON.stringify({ type: 'authenticated' }));
});

client.on('auth_failure', (msg) => {
    console.log(JSON.stringify({ type: 'error', data: msg }));
});

client.on('disconnected', () => {
    connected = false;
    console.log(JSON.stringify({ type: 'disconnected' }));
});

client.on('message', (msg) => {
    console.log(JSON.stringify({ type: 'message', data: { from: msg.from, body: msg.body } }));
});

// Handle stdin commands
process.stdin.setEncoding('utf8');
let buffer = '';

process.stdin.on('data', async (chunk) => {
    buffer += chunk;
    const lines = buffer.split('\n');
    buffer = lines.pop();
    
    for (const line of lines) {
        if (!line.trim()) continue;
        try {
            const cmd = JSON.parse(line.trim());
            await handleCommand(cmd);
        } catch (e) {
            console.log(JSON.stringify({ type: 'error', data: e.message }));
        }
    }
});

async function handleCommand(cmd) {
    const action = cmd.action;
    
    if (action === 'send_message') {
        try {
            const chatId = cmd.phone.includes('@c.us') ? cmd.phone : `${cmd.phone}@c.us`;
            const result = await client.sendMessage(chatId, cmd.message);
            console.log(JSON.stringify({ type: 'result', data: { success: true, id: result.id } }));
        } catch (e) {
            console.log(JSON.stringify({ type: 'result', data: { success: false, error: e.message } }));
        }
    }
    else if (action === 'get_contacts') {
        try {
            const contacts = await client.getContacts();
            const result = contacts.map(c => ({
                id: c.id._serialized,
                name: c.name || c.pushname || '',
                number: c.number || '',
                isMyContact: c.isMyContact
            }));
            console.log(JSON.stringify({ type: 'result', data: { contacts: result } }));
        } catch (e) {
            console.log(JSON.stringify({ type: 'result', data: { contacts: [] } }));
        }
    }
    else if (action === 'get_chats') {
        try {
            const chats = await client.getChats();
            const result = chats.map(c => ({
                id: c.id._serialized,
                name: c.name,
                isGroup: c.isGroup,
                unreadCount: c.unreadCount
            }));
            console.log(JSON.stringify({ type: 'result', data: { chats: result } }));
        } catch (e) {
            console.log(JSON.stringify({ type: 'result', data: { chats: [] } }));
        }
    }
    else if (action === 'stop') {
        await client.destroy();
        process.exit(0);
    }
}

// Start client
console.log(JSON.stringify({ type: 'starting' }));
client.initialize().catch(e => {
    console.log(JSON.stringify({ type: 'error', data: e.message }));
    process.exit(1);
});

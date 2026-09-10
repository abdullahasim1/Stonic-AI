/**
 * WhatsApp Simple Integration (whatsapp-web.js)
 * QR code scan se connect hota hai — jaise WhatsApp Web
 */
const { Client, LocalAuth } = require('whatsapp-web.js');
const qrcode = require('qrcode-terminal');

class WhatsAppSimple {
    constructor() {
        this.client = new Client({
            authStrategy: new LocalAuth({ dataPath: './.wwebjs_auth' }),
            puppeteer: {
                headless: true,
                executablePath: '/usr/bin/google-chrome',
                args: ['--no-sandbox', '--disable-setuid-sandbox', '--disable-dev-shm-usage']
            }
        });
        this.connected = false;
        this.qr = null;
        this.contacts = [];
        this.messages = [];

        this.client.on('qr', (qr) => {
            this.qr = qr;
            console.log('\n📱 WhatsApp QR Code — Scan karo phone se:\n');
            qrcode.generate(qr, { small: true });
        });

        this.client.on('ready', () => {
            this.connected = true;
            console.log('✅ WhatsApp Connected!');
            this.loadContacts();
        });

        this.client.on('authenticated', () => {
            console.log('🔐 WhatsApp Authenticated');
        });

        this.client.on('auth_failure', (msg) => {
            console.log('❌ Auth Failure:', msg);
        });

        this.client.on('disconnected', () => {
            this.connected = false;
            console.log('🔌 WhatsApp Disconnected');
        });

        this.client.on('message', (msg) => {
            this.messages.push({
                from: msg.from,
                body: msg.body,
                timestamp: msg.timestamp,
                fromMe: msg.fromMe
            });
        });
    }

    async start() {
        console.log('🚀 Starting WhatsApp...');
        await this.client.initialize();
    }

    async stop() {
        await this.client.destroy();
    }

    async loadContacts() {
        try {
            this.contacts = await this.client.getContacts();
            console.log(`📞 Loaded ${this.contacts.length} contacts`);
        } catch (e) {
            console.log('Contacts load error:', e.message);
        }
    }

    async sendMessage(phone, message) {
        // Format: 923001234567@c.us
        const chatId = phone.includes('@c.us') ? phone : `${phone}@c.us`;
        try {
            const result = await this.client.sendMessage(chatId, message);
            return { success: true, id: result.id };
        } catch (e) {
            return { success: false, error: e.message };
        }
    }

    async getChats() {
        try {
            const chats = await this.client.getChats();
            return chats.map(c => ({
                id: c.id._serialized,
                name: c.name,
                isGroup: c.isGroup,
                unreadCount: c.unreadCount,
                lastMessage: c.lastMessage?.body || ''
            }));
        } catch (e) {
            return [];
        }
    }

    getContacts() {
        return this.contacts.map(c => ({
            id: c.id._serialized,
            name: c.name || c.pushname || '',
            number: c.number || '',
            isMyContact: c.isMyContact
        }));
    }

    getStatus() {
        return {
            connected: this.connected,
            qr: this.qr,
            contacts: this.contacts.length,
            messages: this.messages.length
        };
    }
}

module.exports = WhatsAppSimple;

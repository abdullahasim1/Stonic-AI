/**
 * Social Simple — Personal Instagram & Facebook via persistent browser
 * ============================================================
 * No API keys. One Node process manages both accounts with
 * dedicated Chrome profiles (session persists after manual login).
 *
 * JSON IPC on stdout/stdin (same protocol as whatsapp_simple.js).
 */
const path = require("path");
const puppeteer = require("puppeteer");

const ROOT = path.resolve(__dirname, "..");
const CHROME = "/usr/bin/google-chrome";

const BASE_ARGS = [
  "--no-sandbox",
  "--disable-setuid-sandbox",
  "--disable-dev-shm-usage",
  "--disable-gpu",
  "--no-first-run",
  "--disable-notifications",
];

let browsers = {}; // { instagram: {browser, page}, facebook: {browser, page} }

function out(obj) {
  console.log(JSON.stringify(obj));
}

async function launch(platform) {
  if (browsers[platform] && browsers[platform].browser) {
    return browsers[platform];
  }

  const userDataDir = path.join(ROOT, `.social_profile_${platform}`);
  const browser = await puppeteer.launch({
    headless: false, // Visible for login; session persists afterwards
    executablePath: CHROME,
    args: [...BASE_ARGS, `--user-data-dir=${userDataDir}`, `--window-size=1280,900`],
  });

  const pages = await browser.pages();
  const page = pages[0] || (await browser.newPage());
  await page.setViewport({ width: 1280, height: 900 });
  page.setDefaultTimeout(30000);

  browsers[platform] = { browser, page };
  return browsers[platform];
}

async function close(platform) {
  const entry = browsers[platform];
  if (entry) {
    try { await entry.browser.close(); } catch (_) {}
    delete browsers[platform];
  }
}

// ── Login state detection ─────────────────────────────────
const LOGIN_HINTS = {
  instagram: [
    'input[name="username"]',        // login form
    'form[id="loginForm"]',
  ],
  facebook: [
    'input[name="email"]',           // login form (may also appear in cookie walls)
    'input[name="pass"]',
    'form[action*="login"]',
  ],
};

async function is_logged_in(page, platform) {
  const hints = LOGIN_HINTS[platform] || [];
  for (const sel of hints) {
    try {
      if (await page.$(sel)) return false;
    } catch (_) {}
  }
  return true;
}

// ── Platform actions ─────────────────────────────────────

async function ig_dm(page, target, message) {
  // Instagram DM via username — direct thread URL
  await page.goto(`https://www.instagram.com/${target}/`, { waitUntil: "networkidle2", timeout: 60000 });

  const logged = await is_logged_in(page, "instagram");
  if (!logged) return { success: false, needs_login: true, error: "Instagram login required" };

  // Click Message button on profile
  const msgBtnHandle = await page.evaluateHandle(() => {
    const btns = Array.from(document.querySelectorAll('div[role="button"], button'));
    return btns.find(b => (b.textContent || "").trim() === "Message") || null;
  });
  const msgBtn = msgBtnHandle && msgBtnHandle.asElement ? msgBtnHandle.asElement() : null;
  if (!msgBtn) {
    return { success: false, error: "Message button not found (private account or not following)" };
  }
  await msgBtn.click();
  await page.waitForSelector('textarea[placeholder*="Message"], div[role="textbox"]', { timeout: 15000 }).catch(() => {});

  const box = await page.$('textarea[placeholder*="Message"], div[role="textbox"]');
  if (!box) return { success: false, error: "Message input not found" };

  await box.type(message, { delay: 30 });
  await page.keyboard.press("Enter");
  await new Promise(r => setTimeout(r, 1500));
  return { success: true, sent_to: target };
}

async function ig_notifications(page) {
  await page.goto("https://www.instagram.com/", { waitUntil: "networkidle2", timeout: 60000 });
  const logged = await is_logged_in(page, "instagram");
  if (!logged) return { success: false, needs_login: true, error: "Instagram login required" };

  const notifs = await page.evaluate(() => {
    const items = Array.from(document.querySelectorAll('div[role="menuitem"], div[role="button"]'))
      .map(el => (el.textContent || "").trim())
      .filter(t => t && t.length > 10 && t.length < 200)
      .slice(0, 20);
    return items;
  }).catch(() => []);
  return { success: true, notifications: notifs };
}

async function ig_feed(page) {
  await page.goto("https://www.instagram.com/", { waitUntil: "networkidle2", timeout: 60000 });
  const logged = await is_logged_in(page, "instagram");
  if (!logged) return { success: false, needs_login: true, error: "Instagram login required" };

  const feed = await page.evaluate(() => {
    const arts = Array.from(document.querySelectorAll("article"));
    return arts.slice(0, 15).map(a => {
      const user = a.querySelector("header a")?.textContent || "";
      const caption = a.querySelector('div[data-baseweb="light"]')?.textContent || "";
      return { user, caption: caption.slice(0, 120) };
    });
  }).catch(() => []);
  return { success: true, feed };
}

async function fb_notifications(page) {
  await page.goto("https://www.facebook.com/notifications", { waitUntil: "networkidle2", timeout: 60000 });
  const logged = await is_logged_in(page, "facebook");
  if (!logged) return { success: false, needs_login: true, error: "Facebook login required" };

  const notifs = await page.evaluate(() => {
    const items = Array.from(document.querySelectorAll('div[role="article"]'))
      .map(el => (el.textContent || "").trim())
      .filter(t => t && t.length > 5 && t.length < 250)
      .slice(0, 20);
    return items;
  }).catch(() => []);
  return { success: true, notifications: notifs };
}

async function fb_feed(page) {
  await page.goto("https://www.facebook.com/", { waitUntil: "networkidle2", timeout: 60000 });
  const logged = await is_logged_in(page, "facebook");
  if (!logged) return { success: false, needs_login: true, error: "Facebook login required" };

  const feed = await page.evaluate(() => {
    const items = Array.from(document.querySelectorAll('div[role="feed"] div[role="article"], div[data-testid="story-subtitle"]'))
      .map(el => (el.textContent || "").trim())
      .filter(t => t && t.length > 10 && t.length < 300)
      .slice(0, 15);
    return items;
  }).catch(() => []);
  return { success: true, feed };
}

async function fb_dm(page, target, message) {
  // Target: full profile URL or username
  const url = target.startsWith("http")
    ? target
    : `https://www.facebook.com/${target}`;
  await page.goto(url, { waitUntil: "networkidle2", timeout: 60000 });

  const logged = await is_logged_in(page, "facebook");
  if (!logged) return { success: false, needs_login: true, error: "Facebook login required" };

  // Click Messenger button on profile
  const msgBtn = await page.evaluateHandle(() => {
    const links = Array.from(document.querySelectorAll('a[role="link"], a[href*="/messages"]'));
    return links.find(l => (l.getAttribute("aria-label") || "").toLowerCase().includes("message")) || null;
  });
  const el = msgBtn && msgBtn.asElement ? msgBtn.asElement() : null;
  if (!el) return { success: false, error: "Messenger button not found on this profile" };
  await el.click();

  await page.waitForSelector('div[role="textbox"][contenteditable="true"], textarea', { timeout: 20000 }).catch(() => {});
  const box = await page.$('div[role="textbox"][contenteditable="true"], textarea');
  if (!box) return { success: false, error: "Message input not found" };

  await box.type(message, { delay: 30 });
  await page.keyboard.press("Enter");
  await new Promise(r => setTimeout(r, 1500));
  return { success: true, sent_to: target };
}

// ── Command dispatch ─────────────────────────────────────

async function handleCommand(cmd) {
  const action = cmd.action || "";
  const platform = cmd.platform || ""; // "instagram" | "facebook"

  try {
    if (action === "login") {
      const { page } = await launch(platform);
      const url = platform === "instagram" ? "https://www.instagram.com/" : "https://www.facebook.com/";
      await page.goto(url, { waitUntil: "networkidle2", timeout: 60000 });
      out({ type: "result", data: { success: true, message: `Browser open — please login manually. Session will persist in .social_profile_${platform}` } });
      return;
    }

    if (action === "status") {
      let logged = false;
      if (browsers[platform] && browsers[platform].page) {
        logged = await is_logged_in(browsers[platform].page, platform).catch(() => false);
      }
      out({ type: "result", data: {
        platform,
        running: Boolean(browsers[platform]),
        logged_in: logged,
        profile_exists: require("fs").existsSync(path.join(ROOT, `.social_profile_${platform}`)),
      }});
      return;
    }

    if (action === "stop") {
      await close(platform);
      out({ type: "result", data: { success: true, message: `${platform} closed` } });
      return;
    }

    // All following actions need the browser
    const { page } = await launch(platform);
    let result;
    switch (action) {
      case "dm":       result = platform === "instagram" ? await ig_dm(page, cmd.target, cmd.message) : await fb_dm(page, cmd.target, cmd.message); break;
      case "notifications": result = platform === "instagram" ? await ig_notifications(page) : await fb_notifications(page); break;
      case "feed":     result = platform === "instagram" ? await ig_feed(page) : await fb_feed(page); break;
      default:
        out({ type: "result", data: { success: false, error: `Unknown action: ${action}` } });
        return;
    }
    out({ type: "result", data: result });
  } catch (e) {
    out({ type: "result", data: { success: false, error: e.message } });
  }
}

// ── stdin IPC ─────────────────────────────────────────────
process.stdin.setEncoding("utf8");
let buffer = "";
process.stdin.on("data", async (chunk) => {
  buffer += chunk;
  const lines = buffer.split("\n");
  buffer = lines.pop();
  for (const line of lines) {
    if (!line.trim()) continue;
    try {
      await handleCommand(JSON.parse(line.trim()));
    } catch (e) {
      out({ type: "result", data: { success: false, error: e.message } });
    }
  }
});

out({ type: "starting" });

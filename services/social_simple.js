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

let browsers = {}; // { instagram: {browser, page}, facebook: {...}, youtube: {...} }

function out(obj) {
  console.log(JSON.stringify(obj));
}

async function launch(platform, visible = false) {
  if (browsers[platform] && browsers[platform].browser) {
    return browsers[platform];
  }

  const userDataDir = path.join(ROOT, `.social_profile_${platform}`);
  const browser = await puppeteer.launch({
    headless: visible ? false : "new", // Visible only for manual login; else new headless (full Chrome)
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

// ── YouTube (no login needed for watch/search) ────────────

async function yt_search_and_play(page, query) {
  await page.goto("https://www.youtube.com/", { waitUntil: "networkidle2", timeout: 60000 });

  const box = await page.$('input[name="search_query"], input#search');
  if (!box) return { success: false, error: "Search box not found" };
  await box.type(query, { delay: 40 });
  await page.keyboard.press("Enter");

  // Wait for results and click first video
  await page.waitForSelector("ytd-video-renderer a#thumbnail, a#video-title", { timeout: 20000 }).catch(() => {});
  const video = await page.$("ytd-video-renderer a#thumbnail, a#video-title");
  if (!video) return { success: false, error: `No results found for: ${query}` };
  await video.click();

  await new Promise(r => setTimeout(r, 3000));
  return { success: true, playing: query, url: page.url() };
}

async function yt_control(page, control) {
  // Works on an open YouTube watch page; navigates to / if closed
  if (!page.url().includes("youtube.com/watch")) {
    await page.goto("https://www.youtube.com/", { waitUntil: "networkidle2", timeout: 60000 }).catch(() => {});
    if (!page.url().includes("youtube.com/watch")) {
      return { success: false, error: "No video playing. Play something first." };
    }
  }

  const playerState = await page.evaluate(() => {
    const v = document.querySelector("video.html5-main-video, video");
    return v ? { found: true, paused: v.paused, muted: v.muted, volume: v.volume, time: v.currentTime } : { found: false };
  }).catch(() => ({ found: false }));

  if (!playerState.found) return { success: false, error: "Video player not found" };

  switch (control) {
    case "pause":
      if (!playerState.paused) await page.keyboard.press("k");
      return { success: true, state: "paused" };
    case "play":
      if (playerState.paused) await page.keyboard.press("k");
      return { success: true, state: "playing" };
    case "toggle":
      await page.keyboard.press("k");
      return { success: true, state: playerState.paused ? "playing" : "paused" };
    case "next":
      await page.keyboard.press("Shift+n");
      return { success: true, state: "next" };
    case "previous":
      await page.keyboard.press("Shift+p");
      return { success: true, state: "previous" };
    case "volume_up":
      await page.keyboard.press("ArrowUp");
      return { success: true, state: "volume_up" };
    case "volume_down":
      await page.keyboard.press("ArrowDown");
      return { success: true, state: "volume_down" };
    case "mute":
      await page.keyboard.press("m");
      return { success: true, state: "muted" };
    case "fullscreen":
      await page.keyboard.press("f");
      return { success: true, state: "fullscreen" };
    default:
      return { success: false, error: `Unknown control: ${control}` };
  }
}

async function yt_now_playing(page) {
  if (!page.url().includes("youtube.com/watch")) {
    return { success: true, playing: null, message: "Kuch play nahi hai" };
  }
  const info = await page.evaluate(() => {
    const title = document.querySelector("h1.ytd-watch-metadata yt-formatted-string, h1.title");
    return { title: title ? title.textContent.trim() : "", url: location.href };
  }).catch(() => null);

  if (!info || !info.title) return { success: true, playing: null, message: "Kuch play nahi hai" };
  return { success: true, playing: info.title, url: info.url };
}

async function yt_search_results(page, query) {
  // Search without playing — return top results
  await page.goto(`https://www.youtube.com/results?search_query=${encodeURIComponent(query)}`, { waitUntil: "networkidle2", timeout: 60000 });

  const results = await page.evaluate(() => {
    const vids = Array.from(document.querySelectorAll("ytd-video-renderer"));
    return vids.slice(0, 10).map(v => {
      const link = v.querySelector("a#video-title");
      return {
        title: link ? link.textContent.trim() : "",
        url: link ? link.href : "",
        channel: v.querySelector("ytd-channel-name a")?.textContent.trim() || "",
        views: v.querySelector("#metadata-line span")?.textContent.trim() || "",
      };
    }).filter(r => r.title);
  }).catch(() => []);

  return { success: true, query, results };
}

// ── Command dispatch ─────────────────────────────────────

async function handleCommand(cmd) {
  const action = cmd.action || "";
  const platform = cmd.platform || ""; // "instagram" | "facebook"

  try {
    if (action === "login") {
      const { page } = await launch(platform, true); // Visible browser for manual login
      const url = platform === "instagram" ? "https://www.instagram.com/"
        : platform === "facebook" ? "https://www.facebook.com/"
        : "https://www.youtube.com/";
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

    if (platform === "youtube") {
      // YouTube needs no login — direct actions
      switch (action) {
        case "play":        result = await yt_search_and_play(page, cmd.query); break;
        case "search":      result = await yt_search_results(page, cmd.query); break;
        case "control":     result = await yt_control(page, cmd.control); break;
        case "now_playing": result = await yt_now_playing(page); break;
        default:
          out({ type: "result", data: { success: false, error: `Unknown action: ${action}` } });
          return;
      }
    } else {
      switch (action) {
        case "dm":       result = platform === "instagram" ? await ig_dm(page, cmd.target, cmd.message) : await fb_dm(page, cmd.target, cmd.message); break;
        case "notifications": result = platform === "instagram" ? await ig_notifications(page) : await fb_notifications(page); break;
        case "feed":     result = platform === "instagram" ? await ig_feed(page) : await fb_feed(page); break;
        default:
          out({ type: "result", data: { success: false, error: `Unknown action: ${action}` } });
          return;
      }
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

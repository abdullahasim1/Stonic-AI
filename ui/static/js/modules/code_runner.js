// =========================================================
// CODE RUNNER MODULE (code_runner.js)
// =========================================================

import { playSciFiSound } from "./state.js";

export function initCodeRunner(onTownSpeech) {
  const runBtn = document.getElementById("btn-run-code");
  const langSelect = document.getElementById("code-lang-selector");
  const interactiveCodeInput = document.getElementById(
    "interactive-code-input",
  );
  const execStatusBadge = document.getElementById("exec-status-badge");
  const outputContentEl = document.getElementById("code-runner-output");
  const execDurationTag = document.getElementById("exec-duration-tag");

  runBtn?.addEventListener("click", async () => {
    if (!interactiveCodeInput) return;
    const code = interactiveCodeInput.value.trim();
    const lang = langSelect ? langSelect.value : "python";
    if (!code) return;

    playSciFiSound("activate");
    if (execStatusBadge) {
      execStatusBadge.textContent = "EXECUTING...";
      execStatusBadge.style.color = "var(--neon-orange)";
    }
    if (outputContentEl)
      outputContentEl.textContent = "Running code on local system...";

    const startTime = performance.now();
    try {
      const res = await fetch("/api/code/run", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ code, lang }),
      });
      const data = await res.json();
      const dur = ((performance.now() - startTime) / 1000).toFixed(2);
      if (execDurationTag) execDurationTag.textContent = `${dur}s`;

      if (outputContentEl)
        outputContentEl.textContent = data.output || "(No standard output)";
      if (execStatusBadge) {
        execStatusBadge.textContent = data.success ? "SUCCESS" : "FAILED";
        execStatusBadge.style.color = data.success
          ? "var(--neon-green)"
          : "var(--neon-red)";
      }
      if (onTownSpeech) onTownSpeech("BOB", `Script executed in ${dur}s.`);
    } catch (err) {
      if (outputContentEl)
        outputContentEl.textContent = "Execution Error: " + err;
      if (execStatusBadge) {
        execStatusBadge.textContent = "ERROR";
        execStatusBadge.style.color = "var(--neon-red)";
      }
    }
  });
}

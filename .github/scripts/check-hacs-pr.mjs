// Checks the HACS PR for the curing-chamber-bridge integration.
// Compares the current state with .github/hacs-pr-state.json.
// If something changed, it opens an issue in this repo (GitHub emails the repo owner).
// Works without PNPM/npm installs: plain Node 20 fetch only.

import fs from "node:fs";

const OWNER = "hacs";
const REPO = "default";
const PR = 16295;
const TOKEN = process.env.GITHUB_TOKEN;
const MY_REPO = process.env.GITHUB_REPOSITORY;
const STATE_FILE = ".github/hacs-pr-state.json";
const DRY = process.env.DRY_RUN === "1";

const headers = {
  ...(TOKEN ? { Authorization: `Bearer ${TOKEN}` } : {}),
  Accept: "application/vnd.github+json",
  "User-Agent": "hacs-pr-monitor",
  "X-GitHub-Api-Version": "2022-11-28",
};

async function gh(url, opts = {}) {
  const r = await fetch(url, {
    ...opts,
    headers: { ...headers, ...(opts.headers || {}) },
  });
  if (!r.ok) throw new Error(`${r.status} ${url}: ${(await r.text()).slice(0, 300)}`);
  return r.json();
}

function oneLine(s, n = 300) {
  return (s || "").replace(/\s+/g, " ").trim().slice(0, n);
}

const pr = await gh(`https://api.github.com/repos/${OWNER}/${REPO}/pulls/${PR}`);
const comments = await gh(`https://api.github.com/repos/${OWNER}/${REPO}/issues/${PR}/comments?per_page=100`);
const reviews = await gh(`https://api.github.com/repos/${OWNER}/${REPO}/pulls/${PR}/reviews?per_page=100`);
const checkRuns = (await gh(`https://api.github.com/repos/${OWNER}/${REPO}/commits/${pr.head.sha}/check-runs?per_page=100`)).check_runs;

const snapshot = {
  state: pr.state,
  merged: !!pr.merged_at,
  merged_at: pr.merged_at || null,
  closed_at: pr.closed_at || null,
  head_sha: pr.head.sha,
  labels: (pr.labels || []).map((l) => l.name).sort(),
  comment_ids: comments.map((c) => c.id),
  review_ids: reviews.map((r) => r.id),
  failing_checks: [...new Set(checkRuns.filter((c) => c.conclusion === "failure").map((c) => c.name))].sort(),
};

const prev = fs.existsSync(STATE_FILE) ? JSON.parse(fs.readFileSync(STATE_FILE, "utf8")) : null;
const changes = [];

if (prev) {
  if (prev.state !== snapshot.state || prev.merged !== snapshot.merged) {
    changes.push(
      snapshot.merged
        ? `**Merged** at ${snapshot.merged_at}. The integration is now in HACS.`
        : snapshot.state === "closed"
          ? `**Closed without merge** at ${snapshot.closed_at}.`
          : `**State changed** from ${prev.state} to ${snapshot.state}.`
    );
  }
  if (prev.head_sha !== snapshot.head_sha) {
    changes.push(`**New commits** on the PR branch (head ${prev.head_sha.slice(0, 7)} -> ${snapshot.head_sha.slice(0, 7)}).`);
  }

  const newComments = comments.filter((c) => !prev.comment_ids.includes(c.id));
  for (const c of newComments) {
    changes.push(
      `**New comment** by @${c.user.login}${c.user.type === "Bot" ? " (bot)" : ""}:\n> ${oneLine(c.body, 500)}\n${c.html_url}`
    );
  }

  const newReviews = reviews.filter((r) => !prev.review_ids.includes(r.id));
  for (const r of newReviews) {
    changes.push(
      `**New review** by @${r.user.login}: ${r.state}${r.body ? `\n> ${oneLine(r.body, 500)}` : ""}\n${r.html_url}`
    );
  }

  const added = snapshot.failing_checks.filter((n) => !prev.failing_checks.includes(n));
  const fixed = prev.failing_checks.filter((n) => !snapshot.failing_checks.includes(n));
  if (added.length) changes.push(`**New failing checks:** ${added.join(", ")}.`);
  if (fixed.length) changes.push(`**Checks that now pass:** ${fixed.join(", ")}.`);

  const addedLabels = snapshot.labels.filter((l) => !prev.labels.includes(l));
  const removedLabels = prev.labels.filter((l) => !snapshot.labels.includes(l));
  if (addedLabels.length) changes.push(`**Labels added:** ${addedLabels.join(", ")}.`);
  if (removedLabels.length) changes.push(`**Labels removed:** ${removedLabels.join(", ")}.`);
}

const same = prev && JSON.stringify(prev) === JSON.stringify(snapshot);

if (prev && changes.length) {
  const prUrl = `https://github.com/${OWNER}/${REPO}/pull/${PR}`;
  const title = snapshot.merged
    ? `HACS PR #${PR} was merged`
    : snapshot.state === "closed"
      ? `HACS PR #${PR} was closed`
      : `HACS PR #${PR} changed (${new Date().toISOString().slice(0, 16).replace("T", " ")} UTC)`;
  const body = [
    `Monitor for ${prUrl} (${pr.title}).`,
    "",
    ...changes.map((c) => `- ${c}`),
    "",
    `[Open PR #${PR}](${prUrl})`,
    "",
    "_This issue was opened by the scheduled workflow `.github/workflows/hacs-pr-monitor.yml`._",
  ].join("\n");

  console.log(`CHANGE DETECTED:\n${body}`);
  if (!DRY) {
    const issue = await gh(`https://api.github.com/repos/${MY_REPO}/issues`, {
      method: "POST",
      body: JSON.stringify({ title, body }),
    });
    console.log(`Opened issue ${issue.html_url}`);
  }
} else if (!prev) {
  console.log("No state file found. Saved baseline; no issue opened.");
} else {
  console.log(`No changes. state=${snapshot.state} failing_checks=${snapshot.failing_checks.length} comments=${snapshot.comment_ids.length} reviews=${snapshot.review_ids.length}`);
}

if (!same) {
  fs.writeFileSync(STATE_FILE, JSON.stringify(snapshot, null, 2) + "\n");
  console.log("State file updated.");
} else {
  console.log("State file unchanged.");
}

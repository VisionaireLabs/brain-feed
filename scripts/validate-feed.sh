#!/usr/bin/env bash
# validate-feed.sh — run before pushing feed.json changes to catch schema violations
# Usage: bash scripts/validate-feed.sh
# Exit 0 = valid. Exit 1 = violations found (fix before pushing).

set -euo pipefail
REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
FEED_JSON="$REPO_ROOT/feed.json"

node -e "
const fs = require('fs');
const d = JSON.parse(fs.readFileSync('$FEED_JSON', 'utf8'));
const knownTypes = ['self-maintainer', 'self-maintainer-run', 'brain-feed-update', 'contemplation', 'dream', 'task', 'system'];
const DATE_RE = /^\\d{4}-\\d{2}-\\d{2}$/;
const TIME_RE = /^\\d{1,2}:\\d{2}$/;
let errors = 0;
d.feed.forEach((entry, i) => {
  const hasContent = entry.content || entry.summary || entry.preview;
  if (!hasContent) { console.error('feed['+i+'] missing content or summary'); errors++; }
  if (!entry.type) { console.error('feed['+i+'] empty type — must be one of: '+knownTypes.join(', ')); errors++; }
  else if (!knownTypes.includes(entry.type)) { console.error('feed['+i+'] unknown type: '+entry.type+' (allowed: '+knownTypes.join(', ')+')'); errors++; }
  if (!entry.date) { console.error('feed['+i+'] missing required field: date'); errors++; }
  else if (!DATE_RE.test(entry.date)) { console.error('feed['+i+'] date not in YYYY-MM-DD format: '+JSON.stringify(entry.date)); errors++; }
  if (!entry.time) { console.error('feed['+i+'] empty time — all entries must have a timestamp'); errors++; }
  else if (!TIME_RE.test(entry.time)) { console.error('feed['+i+'] time not in HH:MM format: '+JSON.stringify(entry.time)); errors++; }
});
if (errors > 0) {
  console.error('\nfeed.json has ' + errors + ' schema violation(s). Fix before pushing.');
  process.exit(1);
}
console.log('feed.json valid: ' + d.feed.length + ' entries, all typed, dated, and timestamped');
"

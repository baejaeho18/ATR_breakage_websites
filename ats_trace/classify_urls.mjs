// Classify URLs with the blocking lists (EasyList / EasyPrivacy, exceptions removed).
// stdin: jsonl {url, src, type}; stdout: jsonl {url, src, category, filter}
import readline from 'node:readline';
import { loadBlockingEngine, classifyUrl } from './lib/classify.mjs';
const eng = loadBlockingEngine(process.env.ATS_LISTS_DIR || '/home/user/atr_data/lists');
const rl = readline.createInterface({ input: process.stdin });
for await (const line of rl) {
  if (!line.trim()) continue;
  const r = JSON.parse(line);
  const c = classifyUrl(eng, r.url, r.src, r.type || 'script');
  process.stdout.write(JSON.stringify({ url: r.url, src: r.src, category: c ? c.category : null, filter: c ? c.filter : null }) + '\n');
}

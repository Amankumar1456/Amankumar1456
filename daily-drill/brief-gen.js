/* Daily Drill: on-demand brief maker. Runs in the artifact page; no server, no schedule.
   makeBrief({sample, db, date, briefs, want}) -> {brief, notes}. Pure helpers are exported for tests. */
const DD = (() => {
  const EVERGREEN = {
    patterns: ["support deflection","document extraction with confidence and review","hybrid RAG","triage and route","human-in-the-loop","agent with guardrails","evals and observability","workflow automation","rules vs LLM","voice agent"],
    explain: ["symptom vs root cause","trade-offs between two options","scoping a two-week pilot","estimating or pricing the work","handling a client objection"],
    models: ["Second-order effects","Pareto principle","Opportunity cost","Inversion","Survivorship bias","Regression to the mean","Amdahl's law","Little's law","Conway's law","Hanlon's razor","Occam's razor","Margin of safety","Map is not the territory","Simpson's paradox","Diminishing returns","Planning fallacy","Lindy effect","Theory of constraints","Goodhart's law","Base rates","Sunk cost","Chesterton's fence","Fermi estimation","Cobra effect"],
    how: ["TLS handshake","Message queues and at-least-once delivery","Transaction isolation levels","CAP theorem","Rate limiting: token bucket","OAuth 2.0 authorization code flow","Password hashing and salts","How tokenizers split text","Attention in transformers","Embeddings and cosine similarity","Consistent hashing","Load balancers","CDNs","JVM garbage collection","Connection pooling","Event sourcing","Feature flags","Blue-green deployment","Distributed locks and fencing tokens","SaaS unit economics","SQL injection and parameterised queries","Prompt injection","HTTP caching and ETags","DNS resolution","Idempotency keys","Database indexes (B-trees)","Circuit breaker"]
  };
  const SESS = {
    morning: {theme: "AI landscape", spec: '3 "read" items (kinds: news or trend; paper from the last 72 hours; concept or tool) + 1 "quiz" (+ optionally 1 "explain")'},
    afternoon: {theme: "Consulting: problem to pattern", spec: '1 "case" (a real, sourced company problem, or an invented one with "illustrative" in the headline and no source), 1 "quiz" on diagnosing before prescribing, 1 "read" headlined "Pattern of the day: <PATTERN>" (when to use it, quick-win MVP, metric that proves it), 1 "explain" on <EXPLAIN>'},
    evening: {theme: "Foundations and mental models", spec: '1 "read" on the mental model <MODEL>, 1 "read" on how <HOW> works, 1 "quiz", 1 "explain"<RETEACH>'}
  };
  const DIMS = ["decomp","eval","design","coding","client","behavioral","job","general"];
  const dayNum = d => Math.floor(new Date(d + "T00:00:00Z") / 864e5);
  const pick = (list, d) => list[((dayNum(d) % list.length) + list.length) % list.length];

  function recentHeadlines(briefs, date) {
    const out = [];
    (briefs || []).filter(b => b.date !== date).forEach(b => Object.values(b.sessions || {}).forEach(s => (s.items || []).forEach(i => { if (i.headline || i.q) out.push(i.headline || String(i.q).slice(0, 70)); })));
    return out.slice(0, 40);
  }
  function reteach(briefs, date) {
    const prev = (briefs || []).filter(b => b.date < date).sort((a, b) => (a.date < b.date ? 1 : -1))[0];
    if (!prev) return null;
    for (const [sn, s] of Object.entries(prev.sessions || {})) for (let i = 0; i < (s.items || []).length; i++) {
      const p = (prev.progress || {})[sn + "-" + i], it = s.items[i];
      if (p && (p.correct === false || p.grade === 0)) return it.headline || it.q;
    }
    return null;
  }
  function buildPrompt({date, want, briefs}) {
    const p = pick(EVERGREEN.patterns, date), e = pick(EVERGREEN.explain, date), m = pick(EVERGREEN.models, date), h = pick(EVERGREEN.how, date);
    const rt = reteach(briefs, date);
    const parts = want.map(n => `- "${n}": theme "${SESS[n].theme}", ${SESS[n].spec.replace("<PATTERN>", p).replace("<EXPLAIN>", e).replace("<MODEL>", m).replace("<HOW>", h).replace("<RETEACH>", rt ? `, plus 1 extra "quiz" that re-teaches "${rt}" in a new way (the reader got it wrong last time)` : "")}`).join("\n");
    const avoid = recentHeadlines(briefs, date);
    return `You write Aman's daily learning pack for ${date}. Aman: about 4 years Java/Spring Boot enterprise insurance delivery in Bengaluru, moving into Forward Deployed Engineer / Applied AI roles. His projects: SetuHaul (LangGraph freight-exception agent, Redis SET NX EX holds, Llama 3.3 70B via OpenRouter), a biomedical hybrid RAG (BM25 + FAISS + RRF), Spotigoo (WebMCP). Tone: plain, concrete, light-hearted, professional. Short sentences. Never use em-dashes.
Use web search for anything current (news, papers, real company cases). Every fact must come from a page you actually found. Never invent numbers, dates, quotes or URLs. For each sourced item set "confidence" to "Certain", "Likely" or "Uncertain". Tie items to his projects only where honest.
Sessions to write (each has 4 to 6 items, "minutes":10):
${parts}
Do not repeat these recent topics: ${avoid.join(" | ") || "(none)"}
Item shapes (strings unless noted):
read {type:"read",kind:"news|paper|concept|tool|trend",dim,headline (max 12 words),tldr (2-3 sentences),why,say (one first-person sentence),fun (one light line),source:{title,url},confidence}
quiz {type:"quiz",dim,q,options:[4 plausible strings],answer:(integer 0-3, vary the position),why}
case {type:"case",dim,company,headline,confidence,situation,ask,root,pattern,metric,lesson,source:{title,url}}
explain {type:"explain",dim,headline,prompt,model (2-4 sentences)}
dim is one of: ${DIMS.join(", ")}.
Reply with ONLY one JSON object, no markdown fence: {"title":"short specific headline","intro":"one line","sessions":{${want.map(n => `"${n}":{"theme":"${SESS[n].theme}","minutes":10,"items":[...]}`).join(",")}}}`;
  }
  function parseJson(text) {
    const a = text.indexOf("{"), b = text.lastIndexOf("}");
    if (a < 0 || b < a) throw new Error("No JSON in the answer");
    return JSON.parse(text.slice(a, b + 1));
  }
  const strip = v => typeof v === "string" ? v.replace(/\s*—\s*/g, ", ") : Array.isArray(v) ? v.map(strip) : v && typeof v === "object" ? Object.fromEntries(Object.entries(v).map(([k, x]) => [k, strip(x)])) : v;
  const hostPath = u => { try { const x = new URL(u); return x.hostname.replace(/^www\./, "") + x.pathname.replace(/\/$/, ""); } catch (e) { return ""; } };

  // Deterministic checks. Returns {errors, notes}; mutates items to drop unverifiable links.
  function check(obj, want, sources) {
    const errors = [], notes = [], known = new Set((sources || []).map(s => hostPath(s.url)));
    const sess = obj.sessions || {};
    if (!obj.title || !obj.intro) errors.push("missing title or intro");
    want.forEach(n => { if (!sess[n]) errors.push("missing session " + n); });
    for (const [sn, s] of Object.entries(sess)) {
      const items = s.items || [], answers = [];
      if (items.length < 4 || items.length > 7) errors.push(`${sn}: ${items.length} items`);
      if (!items.some(i => i.type === "quiz")) errors.push(`${sn}: no quiz`);
      items.forEach((it, k) => {
        const w = `${sn}[${k}]`;
        if (!["read", "quiz", "case", "explain"].includes(it.type)) { errors.push(w + ": bad type"); return; }
        if (it.type === "quiz") {
          if (!Array.isArray(it.options) || it.options.length !== 4 || !it.q || !it.why) errors.push(w + ": bad quiz");
          if (!Number.isInteger(it.answer) || it.answer < 0 || it.answer > 3) errors.push(w + ": bad answer index"); else answers.push(it.answer);
        } else if (!it.headline) errors.push(w + ": no headline");
        if (it.type === "read" && !(it.tldr && it.why && it.say)) errors.push(w + ": read card incomplete");
        if (it.type === "explain" && !(it.prompt && it.model)) errors.push(w + ": explain incomplete");
        if (it.type === "case" && !(it.situation && it.root && it.pattern && it.metric)) errors.push(w + ": case incomplete");
        if (it.dim && !DIMS.includes(it.dim)) it.dim = "general";
        if (it.source && it.source.url) {
          if (!/^https:\/\//.test(it.source.url) || !known.has(hostPath(it.source.url))) {
            notes.push(`${w}: link not found in the search results, removed`);
            it.source = {title: it.source.title || "Source (unverified)", url: ""};
            it.confidence = "Uncertain";
          }
        } else if ((it.type === "read" || it.type === "case") && !/illustrative/i.test(it.headline || "")) {
          it.confidence = "Uncertain"; notes.push(`${w}: no source`);
        }
      });
      if (answers.length >= 3 && new Set(answers).size < 2) errors.push(`${sn}: quiz answers all in one position`);
    }
    return {errors, notes};
  }

  async function makeBrief({sample, db, date, briefs, want, onStatus}) {
    const lim = sample.limits ? await sample.limits() : {};
    if (!lim.webSearch) throw new Error("Web search is not available in this view, so I can't source the cards. Open the page in the Claude app and try again.");
    onStatus && onStatus("Asking Sonnet (about a minute)…");
    const r = await sample(buildPrompt({date, want, briefs}), {model: "claude-sonnet-5-5", webSearch: true, cache: false});
    if (r.truncated) throw new Error("The answer was cut off. Try fewer sessions.");
    const obj = strip(parseJson(r.text));
    const {errors, notes} = check(obj, want, r.sources);
    if (errors.length) throw new Error("The draft failed checks: " + errors.slice(0, 4).join("; ") + ". Nothing was saved. Tap again to retry.");
    const ref = db.doc("briefs/" + date), snap = await ref.get();
    const now = new Date().toISOString();
    if (snap.exists) {
      const cur = snap.data();
      await ref.update({sessions: {...(cur.sessions || {}), ...obj.sessions}, updatedAt: now});
    } else {
      await ref.set({date, title: obj.title, intro: obj.intro, sessions: obj.sessions, createdBy: "On-demand (Sonnet)", createdAt: now});
    }
    return {title: obj.title, notes, sources: (r.sources || []).length};
  }
  return {EVERGREEN, buildPrompt, parseJson, check, strip, reteach, recentHeadlines, pick, makeBrief};
})();
if (typeof module !== "undefined") module.exports = DD;

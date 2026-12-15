const assert = require("assert"), DD = require("../brief-gen.js");
const item = (t, x = {}) => ({type: t, dim: "design", headline: "H", tldr: "t", why: "w", say: "s", ...x});
const quiz = a => ({type: "quiz", dim: "eval", q: "Q", options: ["a","b","c","d"], answer: a, why: "w"});
const good = () => ({title: "T", intro: "I", sessions: {morning: {minutes: 10, items: [
  item("read", {source: {title: "S", url: "https://www.ex.com/a/"}}), item("read", {source: {title: "S2", url: "https://made.up/x"}}),
  item("read", {}), quiz(1)]}}});
// check: verified link kept, made-up link dropped, no-source downgraded
let o = good(), r = DD.check(o, ["morning"], [{url: "https://ex.com/a"}]);
assert.deepStrictEqual(r.errors, []);
assert.strictEqual(o.sessions.morning.items[0].source.url, "https://www.ex.com/a/");
assert.strictEqual(o.sessions.morning.items[1].source.url, "");
assert.strictEqual(o.sessions.morning.items[1].confidence, "Uncertain");
assert.strictEqual(o.sessions.morning.items[2].confidence, "Uncertain");
// check: structural errors
o = good(); o.sessions.morning.items = o.sessions.morning.items.slice(0, 2);
assert.ok(DD.check(o, ["morning", "evening"], []).errors.some(e => /missing session evening/.test(e)));
o = good(); o.sessions.morning.items[3].options.pop();
assert.ok(DD.check(o, ["morning"], []).errors.some(e => /bad quiz/.test(e)));
// em-dash stripped, JSON found inside prose
const p = DD.parseJson('Here you go: {"a":"x — y"} done');
assert.strictEqual(DD.strip(p).a, "x, y");
assert.throws(() => DD.parseJson("no json"));
// rotation is deterministic and never repeats back to back
assert.notStrictEqual(DD.pick(DD.EVERGREEN.patterns, "2026-12-15"), DD.pick(DD.EVERGREEN.patterns, "2026-12-16"));
assert.strictEqual(DD.pick(DD.EVERGREEN.how, "2026-12-15"), DD.pick(DD.EVERGREEN.how, "2026-12-15"));
// reteach picks yesterday's missed quiz; prompt includes it, avoid list and only wanted sessions
const prev = {date: "2026-12-14", sessions: {morning: {items: [quiz(0)]}}, progress: {"morning-0": {correct: false}}};
prev.sessions.morning.items[0].q = "What is RRF?";
assert.strictEqual(DD.reteach([prev], "2026-12-15"), "What is RRF?");
const pr = DD.buildPrompt({date: "2026-12-15", want: ["evening"], briefs: [prev]});
assert.ok(pr.includes("What is RRF?") && pr.includes('"evening"') && !pr.includes('"afternoon":{'));
console.log("brief-gen tests OK; prompt chars:", pr.length);

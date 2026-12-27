/* CONCISE VERSION: main text plus lettered appendices (Figure A1, Table B1, ...). ::references places the list.
 * Builds the Word document from proposal_concise.md, tables.json and ../figures.
 *   node build_concise.js [output.docx]       (needs the npm packages "docx" and "jszip")
 * Markup: # / ## headings with optional {#S:key}; **bold**, *italic*, `code`, T~1~ subscript;
 * [@key,key] citations; {F:key} {T:key} {E:key} {S:key} cross-references;
 * ::eq key | ::figure key|file|width in|caption | ::table key|widths|caption ... ::end | ::data key
 * All numbering is automatic, and the build stops on an unknown or unused item. */
const fs = require("fs"), path = require("path");
const D = require("docx");
const { Paragraph, TextRun, Table, TableRow, TableCell, AlignmentType: AT, WidthType, ShadingType, BorderStyle,
  HeadingLevel, Math: OMath, MathRun: R, MathFraction, MathSubScript, MathSuperScript, MathSubSuperScript, MathSum,
  MathRadical, ExternalHyperlink } = D;
const HERE = __dirname, FIG = path.join(HERE, "..", "figures");
const FONT = "Times New Roman", W = 9026, NAVY = "000000";
const src = fs.readFileSync(path.join(HERE, "proposal_concise.md"), "utf8").split(/\r?\n/);
const DATA = JSON.parse(fs.readFileSync(path.join(HERE, "tables.json"), "utf8"));

// Main and secondary result tables, taken unchanged from tables.json.
{
  const sev = DATA.severity, F = DATA.protocolfc, row = (t, s) => t.rows.find((q) => q[0] === s), dash = (n) => Array(n).fill("–");
  if (DATA.cross.rows.length !== 11 || !sev.header.slice(1, 4).every((h) => /^NRMSE mask/.test(h)) || !sev.header.slice(4, 7).every((h) => /^NRMSE field/.test(h))
    || !sev.header.slice(7).every((h) => /^SSIM/.test(h)) || F.header.join() !== "Scenario,NRMSE, F,NRMSE, C,C − F,SSIM, F,SSIM, C") throw Error("table source changed");
  DATA.key = { widths: [1826, 720, 720, 720, 720, 720, 720, 720, 720, 720, 720], small: true,
    caption: "Main results at 64³ (Protocol C, evaluation mask). Orig.: Original; U and T: Bloch Config U and T; Config T is exploratory.",
    group: [["", 1], ["NRMSE vs no motion", 3], ["SSIM vs no motion", 3], ["NRMSE vs Orig.", 2], ["SSIM vs Orig.", 2]],
    header: ["Scan", "Orig.", "U", "T", "Orig.", "U", "T", "U", "T", "U", "T"],
    rows: DATA.cross.rows.map((c) => { const v = row(sev, c[0]); return [c[0], ...(v ? [...v.slice(1, 4), ...v.slice(7)] : dash(6)), c[1], c[3], c[2], c[4]]; }) };
  DATA.extra = { widths: [1326, 1100, 1100, 1100, 1100, 1100, 1100, 1100], small: true,
    caption: "Whole-field NRMSE against no motion (Protocol C), and Original data under Protocol F and Protocol C (evaluation mask), 64³.",
    group: [["", 1], ["Whole-field NRMSE", 3], ["Original: masked NRMSE", 3], ["SSIM", 1]],
    header: ["Scenario", "Orig.", "U", "T", "Protocol F", "Protocol C", "C − F", "Protocol F"],
    rows: sev.rows.map((v) => [v[0], ...v.slice(4, 7), ...row(F, v[0]).slice(1, 5)]) };
  if (DATA.cross.header.join() !== "Scan,NRMSE, Config U,SSIM, Config U,NRMSE, Config T,SSIM, Config T") throw Error("cross table changed");
}

const REFS = {
  schauman: "Schauman S, van Niekerk A, Norbeck O, Rydén H, Avventi E, Skare S. An exploration of motion-sampling interactions in 3D MRI for neuroimaging. Magn Reson Med. 2026;95(3):1448–1461. Code: gitlab.com/neuromr_karolinska/motion_sampling_plots (commit cfa3baaa); data: doi:10.5281/zenodo.15697609. doi:10.1002/mrm.70132",
  mrzerocore: "MRzero Core (mrzerocore), version 1.4.0. Python package. Background: Loktyushin A, Herz K, Dang N, et al. MRzero – automated discovery of MRI sequences using supervised learning. Magn Reson Med. 2021;86(2):709–724. https://github.com/MRsources/MRzero-Core",
  pulseq: "Layton KJ, Kroboth S, Jia F, et al. Pulseq: a rapid and hardware-independent pulse sequence prototyping framework. Magn Reson Med. 2017;77(4):1544–1552. doi:10.1002/mrm.26235",
  sigpy: "Ong F, Lustig M. SigPy: a Python package for high performance iterative reconstruction. Proc Int Soc Magn Reson Med. 2019;27:4819.",
  stanisz: "Stanisz GJ, Odrobina EE, Pun J, et al. T1, T2 relaxation and magnetization transfer in tissue at 3T. Magn Reson Med. 2005;54(3):507–512. doi:10.1002/mrm.20605",
};

// ---- equations ----
const t = (s) => new R(s), arr = (a) => (Array.isArray(a) ? a : [typeof a === "string" ? t(a) : a]);
const m = (...x) => x.flatMap(arr);
const fr = (a, b) => new MathFraction({ numerator: arr(a), denominator: arr(b) });
const sb = (a, b) => new MathSubScript({ children: arr(a), subScript: arr(b) });
const sp = (a, b) => new MathSuperScript({ children: arr(a), superScript: arr(b) });
const ss = (a, b, c) => new MathSubSuperScript({ children: arr(a), subScript: arr(b), superScript: arr(c) });
const sum = (b, x) => new MathSum({ children: arr(x), subScript: arr(b) });
const rt = (x) => new MathRadical({ children: arr(x) });
const e1 = () => sb("E", "1"), gap = "      ";
const EQ = {
  bloch: m(fr("d𝐌", "dt"), " = γ 𝐌 × 𝐁 − ", fr(m(sb("M", "x"), "𝐱̂ + ", sb("M", "y"), "𝐲̂"), sb("T", "2")), " − ",
    fr(m("(", sb("M", "z"), " − ", sb("M", "0"), ")𝐳̂"), sb("T", "1"))),
  motion: m(sb("φ", "inst"), "(f) = −θ (f < F/2), +θ (f ≥ F/2);", gap, sb("φ", "drift"), "(f) = −θ + ", fr("2θf", "F − 1")),
  rfphase: m(sb("φ", "n"), " = ", fr("n(n + 1)", "2"), " ψ"),
  frame: m("f(u) = ⌊", fr("u", sb("R", "F")), "⌋"),
  original: m("s(", sb("𝐤", "j"), ") = ", sum("𝐫", m("(", sb("T", "f(j)"), "ρ)(𝐫) ", sp("e", m("−i2π", sb("𝐤", "j"), "·𝐫"))))),
  gre: m("S = PD · sin α · ", fr(m("1 − ", e1()), m("1 − ", e1(), " cos α")), " · ",
    sp("e", m("−TE/", sb("T", "2"), " − TE/", ss("T", "2", "′")))),
  pointmodel: m("s(", sb("𝐤", "j"), ") ≈ ", sum("v", m(sb("w", "v"), " ", sp("e", m("−i2π", sb("𝐤", "j"), "·(", sb("𝐑", "f(j)"), sb("𝐫", "v"), ")"))))),
  ifft: m("x(𝐫) = ", fr("1", sp("N", "3/2")), sum("𝐤", m("s(𝐤) ", sp("e", "i2π𝐤·𝐫/N")))),
  ls: m("x̂ = arg ", sb("min", "x"), " ", fr("1", "2"), ss("‖Ax − y‖", "2", "2"), " + ", fr("λ", "2"), ss("‖x‖", "2", "2")),
  scale: m("s = ", fr("1", m(sb("P", "99"), "(", sb("x", "static"), ")")), gap, sb("α", "s"), " = ",
    fr(sum("Ω", m(sb("B", "0"), sb("O", "0"))), sum("Ω", ss("B", "0", "2")))),
  nrmse: m("NRMSE = ", fr(rt(sum("i∈Ω", sp(m("(", sb("x", "i"), " − ", sb("r", "i"), ")"), "2"))), rt(sum("i∈Ω", ss("r", "i", "2"))))),
  ssim: m("SSIM = ", fr(m("(2", sb("μ", "x"), sb("μ", "r"), " + ", sb("C", "1"), ")(2", sb("σ", "xr"), " + ", sb("C", "2"), ")"),
    m("(", ss("μ", "x", "2"), " + ", ss("μ", "r", "2"), " + ", sb("C", "1"), ")(", ss("σ", "x", "2"), " + ", ss("σ", "r", "2"), " + ", sb("C", "2"), ")"))),
};

// ---- first pass: numbers ----
const total = { F: 0, T: 0, E: 0 }, num = {}, cites = [], cnt = { F: 0, T: 0, E: 0 };
const put = (k, v) => { if (num[k]) throw Error("duplicate " + k); num[k] = v; };
const UNNUMBERED = ["Abstract", "Data and code availability"];
let h1 = 0, h2 = 0, app = "";
const APP = /^Appendix ([A-Z])\. /;
for (const l of src) {
  let x;
  if ((x = l.match(/^(#{1,2}) (.*?)(?: \{#(S:\w+)\})?$/))) {
    if (x[1] === "#") { const a = x[2].match(APP); if (a) { app = a[1]; h2 = 0; cnt.F = cnt.T = 0; } else if (!UNNUMBERED.includes(x[2])) { h1++; h2 = 0; } } else h2++;
    if (x[3]) put(x[3], x[1] === "#" ? `${app || h1}` : `${app || h1}.${h2}`);
  } else if ((x = l.match(/^::(eq|figure|table|data) (\w+)/))) {
    const c = { eq: "E", figure: "F", table: "T", data: "T" }[x[1]];
    if (c === "E") total.E++; else total[c]++;
    put(`${c}:${x[2]}`, (c === "E" ? "" : app) + ++cnt[c]);
  }
  for (const c of l.matchAll(/\[@([\w,]+)\]/g)) for (const k of c[1].split(","))
    if (!cites.includes(k)) { if (!REFS[k]) throw Error("no reference " + k); cites.push(k); }
}
for (const k of Object.keys(REFS)) if (!cites.includes(k)) throw Error("unused reference " + k);
const used = new Set(), order = { F: 0, T: 0, E: 0 };
const ref = (k) => {
  if (!num[k]) throw Error("unknown target " + k);
  const c = k[0];
  if (!used.has(k) && order[c] !== undefined && +num[k]) {
    if (+num[k] !== order[c] + 1) console.log(`  note: ${k} (no. ${num[k]}) is first cited after no. ${order[c]}`);
    order[c] = Math.max(order[c], +num[k]);
  }
  used.add(k); return num[k];
};
const citeText = (ks) => {
  const n = ks.split(",").map((k) => cites.indexOf(k) + 1).sort((a, b) => a - b);
  return "[" + n.join(", ") + "]";
};

// ---- inline markup ----
function runs(s, base = {}) {
  s = s.replace(/(Equation|Figure|Table|Section|Appendix)(s?) \{/g, "$1$2\u00A0{").replace(/(^|[\s(\[])"/g, "$1“").replace(/"/g, "”").replace(/'/g, "’").replace(/\[@([\w,]+)\]/g, (_, k) => citeText(k)).replace(/\{([FTES]:\w+)\}/g, (_, k) => ref(k));
  const out = []; let b = false, i = false, sub = false, code = false, buf = "";
  const flush = () => {
    if (buf) out.push(new TextRun({ text: buf, font: code ? "Consolas" : FONT, ...base, ...(code ? { size: 18 } : {}),
      bold: b !== !!base.bold, italics: i !== !!base.italics, subScript: sub })); buf = "";
  };
  for (let p = 0; p < s.length; p++) {
    if (s.startsWith("**", p) && !code) { flush(); b = !b; p++; }
    else if (s[p] === "*" && !code) { flush(); i = !i; }
    else if (s[p] === "~" && !code) { flush(); sub = !sub; }
    else if (s[p] === "`") { flush(); code = !code; }
    else buf += s[p];
  }
  flush();
  if (b || i || sub || code) throw Error("unbalanced markup: " + s.slice(0, 80));
  return out;
}

// ---- blocks ----
const body = []; let introAt = 0;
const NONE = { style: BorderStyle.NONE, size: 0, color: "auto" }, LINE = { style: BorderStyle.SINGLE, size: 4, color: "BFBFBF" },
  RULE = { style: BorderStyle.SINGLE, size: 10, color: NAVY };
const caption = (label, text, before) => new Paragraph({ style: "Caption", keepNext: before, keepLines: true,
  spacing: before ? { before: 140, after: 70 } : { before: 50, after: 180 },
  alignment: before ? AT.LEFT : AT.CENTER, children: [new TextRun({ text: label + " ", bold: true, font: FONT, size: 19 }), ...runs(text, { size: 19 })] });
function table(widths, header, rows, small, group) {
  if (widths.reduce((a, b) => a + b, 0) !== W) throw Error("table width " + widths);
  const size = small ? 17 : 19, numeric = (c) => /^[\d.,%+−–/ ]+$/.test(c);
  const row = (cells, head, last) => {
    if (cells.length !== widths.length) throw Error("cells: " + cells);
    return new TableRow({ tableHeader: head, cantSplit: true, children: cells.map((c, k) => new TableCell({
      width: { size: widths[k], type: WidthType.DXA }, verticalAlign: D.VerticalAlign.CENTER,
      margins: { top: 50, bottom: 50, left: small ? 60 : 90, right: small ? 60 : 90 },
      shading: head ? { type: ShadingType.CLEAR, fill: "E8EDF5", color: "auto" } : undefined,
      borders: { top: head && !group ? RULE : NONE, bottom: head || last ? RULE : LINE, left: NONE, right: NONE },
      children: [new Paragraph({ keepNext: !last, spacing: { before: 0, after: 0, line: 245 },
        alignment: k && rows.every((r) => numeric(r[k])) ? AT.CENTER : AT.LEFT,
        children: runs(c, { size, bold: head }) })] })) });
  };
  return new Table({ width: { size: W, type: WidthType.DXA }, columnWidths: widths, layout: D.TableLayoutType.FIXED,
    borders: { top: NONE, bottom: NONE, left: NONE, right: NONE, insideHorizontal: NONE, insideVertical: NONE },
    rows: [...(group ? [new TableRow({ tableHeader: true, cantSplit: true, children: group.map(([c, n], g) => new TableCell({ columnSpan: n,
      width: { size: widths.slice(group.slice(0, g).reduce((a, q) => a + q[1], 0)).slice(0, n).reduce((a, b) => a + b, 0), type: WidthType.DXA },
      margins: { top: 50, bottom: 30, left: 40, right: 40 }, shading: { type: ShadingType.CLEAR, fill: "E8EDF5", color: "auto" },
      borders: { top: RULE, bottom: c ? LINE : NONE, left: NONE, right: NONE },
      children: [new Paragraph({ keepNext: true, spacing: { before: 0, after: 0, line: 245 }, alignment: AT.CENTER, children: runs(c, { size, bold: true }) })] })) })] : []), row(header, true, false), ...rows.map((r, i) => row(r, false, i === rows.length - 1))] });
}
const references = () => {
body.push(new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun("References")] }));
cites.forEach((k, i) => {
  const s = REFS[k], u = s.match(/(doi:|https:\/\/)(\S+)$/), kids = [new TextRun({ text: `[${i + 1}]\t` + (u ? s.slice(0, u.index) : s), font: FONT, size: 20 })];
  if (u) kids.push(new ExternalHyperlink({ link: u[1] === "doi:" ? "https://doi.org/" + u[2] : u[0], children: [new TextRun({ text: u[0], style: "Hyperlink", font: FONT, size: 20 })] }));
  body.push(new Paragraph({ indent: { left: 540, hanging: 540 }, tabStops: [{ type: D.TabStopType.LEFT, position: 540 }], spacing: { after: 90 }, keepLines: true, children: kids }));
});
};
const gapP = () => new Paragraph({ spacing: { before: 0, after: 60, line: 200, lineRule: "exact" }, children: [] });
function pngSize(f) { const b = fs.readFileSync(f); return [b.readUInt32BE(16), b.readUInt32BE(20), b]; }

h1 = 0; h2 = 0; app = ""; let para = [], listNo = 0, inList = false;
const flushP = () => { if (para.length) body.push(new Paragraph({ style: "Body", keepNext: /:$/.test(para[para.length - 1]), children: runs(para.join(" ")) })); para = []; };
for (let i = 0; i < src.length; i++) {
  const l = src[i]; let x;
  const isNum = /^\d+\. /.test(l);
  if (!isNum && l !== "") inList = false;
  if (l === "") { flushP(); continue; }
  if ((x = l.match(/^(#{1,2}) (.*?)(?: \{#S:\w+\})?$/))) {
    flushP(); const top = x[1] === "#"; let txt = x[2];
    if (top && APP.test(txt)) { app = txt.match(APP)[1]; h2 = 0; } else if (top) { if (!UNNUMBERED.includes(txt)) { h1++; h2 = 0; txt = `${h1}. ${txt}`; } } else { h2++; txt = `${app || h1}.${h2} ${txt}`; }
    if (h1 === 1 && !introAt) introAt = body.length;
    body.push(new Paragraph({ heading: top ? HeadingLevel.HEADING_1 : HeadingLevel.HEADING_2, pageBreakBefore: APP.test(x[2]), children: [new TextRun(txt)] }));
  } else if ((x = l.match(/^::eq (\w+)/))) {
    flushP(); if (!EQ[x[1]]) throw Error("no equation " + x[1]);
    const cell = (w, p) => new TableCell({ width: { size: w, type: WidthType.DXA }, verticalAlign: D.VerticalAlign.CENTER, children: [p] });
    const eqP = (al, kids) => new Paragraph({ alignment: al, spacing: { before: 80, after: 80, line: 240 }, children: kids });
    body.push(new Table({ width: { size: W, type: WidthType.DXA }, columnWidths: [700, W - 1400, 700], layout: D.TableLayoutType.FIXED,
      borders: { top: NONE, bottom: NONE, left: NONE, right: NONE, insideHorizontal: NONE, insideVertical: NONE },
      rows: [new TableRow({ cantSplit: true, children: [cell(700, eqP(AT.LEFT, [])), cell(W - 1400, eqP(AT.CENTER, [new OMath({ children: EQ[x[1]] })])),
        cell(700, eqP(AT.RIGHT, [new TextRun({ text: `(${num["E:" + x[1]]})`, font: FONT })]))] })] }), new Paragraph({ spacing: { before: 0, after: 60, line: 120, lineRule: "exact" }, children: [] }));
  } else if (l.startsWith("::figure ")) {
    flushP(); const [k, f, w, ...c] = l.slice(9).split("|"), [pw, ph, data] = pngSize(path.join(FIG, f)), px = w * 96;
    body.push(new Paragraph({ alignment: AT.CENTER, keepNext: true, spacing: { before: 120, after: 0, line: 240 }, children: [new D.ImageRun({
      type: "png", data, transformation: { width: Math.round(px), height: Math.round(px * ph / pw) },
      altText: { name: f, title: `Figure ${num["F:" + k]}`, description: c.join("|").replace(/[*~]/g, "").replace(/\{(\w:\w+)\}/g, (_, q) => num[q]) } })] }));
    body.push(caption(`Figure ${num["F:" + k]}.`, c.join("|"), false));
  } else if (l.startsWith("::table ")) {
    flushP(); const [k, w, ...c] = l.slice(8).split("|"), rows = [];
    while (src[++i] !== "::end") rows.push(src[i].split("|"));
    body.push(caption(`Table ${num["T:" + k]}.`, c.join("|"), true), table(w.split(",").map(Number), rows[0], rows.slice(1)), gapP());
  } else if (l.startsWith("::data ")) {
    flushP(); const k = l.slice(7).trim(), d = DATA[k];
    body.push(caption(`Table ${num["T:" + k]}.`, d.caption, true), table(d.widths, d.header, d.rows, d.small, d.group), gapP());
  } else if (l.startsWith("- ")) {
    flushP(); body.push(new Paragraph({ style: "Body", numbering: { reference: "bul", level: 0 }, spacing: { after: 70 }, children: runs(l.slice(2)) }));
  } else if (isNum) {
    flushP(); if (!inList) { listNo++; inList = true; }
    body.push(new Paragraph({ style: "Body", numbering: { reference: "num", level: 0, instance: listNo }, spacing: { after: 70 }, children: runs(l.replace(/^\d+\. /, "")) }));
  } else if (l.startsWith("> ")) {
    flushP(); body.push(new Paragraph({ style: "Body", indent: { left: 500, right: 500 }, border: { left: { style: BorderStyle.SINGLE, size: 18, color: NAVY, space: 10 } }, children: runs(l.slice(2), { italics: true }) }));
  } else if (l === "::references") { flushP(); references();
  } else if (l.startsWith("::")) throw Error("unknown directive " + l);
  else para.push(l);
}
flushP();
for (const k of Object.keys(num)) if (/^[FTE]:/.test(k) && !used.has(k)) throw Error("never cited: " + k);

// ---- title page and document ----
const centre = (text, o, sp_) => new Paragraph({ alignment: AT.CENTER, spacing: sp_, children: [new TextRun({ text, font: FONT, ...o })] });
const front = [
  centre("MRI MotionLab", { size: 30, bold: true, color: NAVY }, { before: 0, after: 100 }),
  new Paragraph({ style: "Title", children: [new TextRun("Bloch-Based MRI Simulation of Motion-Induced Artifacts and K-Space Sampling Interactions")] }),
  centre("Final Project Proposal", { size: 28 }, { before: 60, after: 160 }),
  centre("Team 08", { size: 26, bold: true }, { after: 60 }),
  centre("Nada Hassan  |  Nada Hesham  |  Nayera Sherif  |  Samar Hatem  |  Shahd Ayman", { size: 22 }, { after: 60 }),
  centre("December 2026", { size: 22 }, { after: 120 }),
];
const head = (size, before, after) => ({ run: { font: FONT, size, bold: true, color: NAVY }, paragraph: { spacing: { before, after }, keepNext: true, keepLines: true } });
const doc = new D.Document({
  title: "MRI MotionLab: Final Project Proposal", creator: "Team 08", description: "Bloch-based MRI simulation of motion-induced artifacts and k-space sampling interactions",
  features: { updateFields: false },
  styles: {
    default: { document: { run: { font: FONT, size: 22 }, paragraph: { spacing: { line: 276 } } },
      title: { run: { font: FONT, size: 36, bold: true, color: "000000" }, paragraph: { alignment: AT.CENTER, spacing: { before: 0, after: 200, line: 300 } } },
      heading1: head(28, 280, 110), heading2: head(24, 200, 80) },
    paragraphStyles: [
      { id: "Body", name: "Body Text", basedOn: "Normal", quickFormat: true, run: { font: FONT, size: 22 }, paragraph: { spacing: { after: 120, line: 259 }, alignment: AT.JUSTIFIED } },
      { id: "Caption", name: "caption", basedOn: "Normal", next: "Normal", quickFormat: true, run: { font: FONT, size: 19 } },
      { id: "TOC1", name: "toc 1", basedOn: "Normal", run: { font: FONT, size: 22 }, paragraph: { spacing: { before: 20, after: 0, line: 240 }, tabStops: [{ type: D.TabStopType.RIGHT, position: W, leader: D.LeaderType.DOT }] } },
      { id: "TOC2", name: "toc 2", basedOn: "Normal", run: { font: FONT, size: 20 }, paragraph: { indent: { left: 280 }, spacing: { after: 0, line: 224 }, tabStops: [{ type: D.TabStopType.RIGHT, position: W, leader: D.LeaderType.DOT }] } }],
  },
  numbering: { config: [
    { reference: "bul", levels: [{ level: 0, format: D.LevelFormat.BULLET, text: "•", alignment: AT.LEFT, style: { paragraph: { indent: { left: 500, hanging: 260 } } } }] },
    { reference: "num", levels: [{ level: 0, format: D.LevelFormat.DECIMAL, text: "%1.", alignment: AT.LEFT, style: { paragraph: { indent: { left: 500, hanging: 320 } } } }] }] },
  sections: [{
    properties: { titlePage: true, page: { size: { width: 11906, height: 16838 }, margin: { top: 1440, bottom: 1300, left: 1440, right: 1440 } } },
    headers: { default: new D.Header({ children: [new Paragraph({ alignment: AT.RIGHT, children: [new TextRun({ text: "MRI MotionLab – Final Project Proposal – Team 08", font: FONT, size: 18, color: "595959" })] })] }), first: new D.Header({ children: [new Paragraph("")] }) },
    footers: { default: new D.Footer({ children: [new Paragraph({ alignment: AT.CENTER, children: [new TextRun({ children: ["Page ", D.PageNumber.CURRENT], font: FONT, size: 18, color: "595959" })] })] }), first: new D.Footer({ children: [new Paragraph("")] }) },
    children: [...front, ...body],
  }],
});
const outFile = process.argv[2] || path.join(HERE, "..", "MRI_MotionLab_Final_Proposal_Concise.docx");
const JSZip = require("jszip");
D.Packer.toBuffer(doc).then(async (b) => {
  // Equations that stand alone in a cell become display equations (full-size fractions).
  const zip = await JSZip.loadAsync(b), f = "word/document.xml";
  let n = 0; const xml = (await zip.file(f).async("string")).replace(/<m:oMath>.*?<\/m:oMath>/gs, (e) => { n++; return `<m:oMathPara>${e}</m:oMathPara>`; });
  if (n !== total.E) throw Error("equations wrapped: " + n);
  for (const k of Object.keys(zip.files)) if (zip.files[k].dir) zip.remove(k);
  zip.file(f, xml); b = await zip.generateAsync({ type: "nodebuffer", compression: "DEFLATE" });
  fs.writeFileSync(outFile, b); console.log(path.basename(outFile), b.length, "bytes;", total, "references", cites.length, "sections", h1); });

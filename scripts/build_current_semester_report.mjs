import fs from "node:fs/promises";
import path from "node:path";
import { pathToFileURL } from "node:url";
import { Presentation, PresentationFile } from "@oai/artifact-tool";

const root = process.cwd();
const skillRoot = "C:/Users/DELL/.codex/plugins/cache/openai-primary-runtime/presentations/26.1123.11515/skills/presentations";
const outDir = path.join(root, "output", "presentation");
const buildDir = path.join(root, ".slides-build");
const draft = path.join(buildDir, "current_semester_progress_draft.pptx");
const finalPath = path.join(outDir, "SLIM_Current_Semester_Progress_Amogh_Anshu.pptx");
await fs.mkdir(outDir, { recursive: true });
await fs.mkdir(buildDir, { recursive: true });

const W = 1280, H = 720, FONT = "Arial";
const C = { navy: "#1F456F", blue: "#28558B", ink: "#111111", gray: "#F1F1F1", line: "#C9C9C9", muted: "#666666", white: "#FFFFFF", green: "#2D7A3E", red: "#B63636", amber: "#9B6515", paleBlue: "#EAF1F8" };
const gohrImage = new Uint8Array(await fs.readFile(path.join(root, "assets", "papers", "gohr-network-figure.jpg")));
const slimFigure = new Uint8Array(await fs.readFile(path.join(root, "assets", "papers", "slim-figure2-top-05.jpg")));
const roc = new Uint8Array(await fs.readFile(path.join(root, "results", "roc_curve.png")));
const matrix = new Uint8Array(await fs.readFile(path.join(root, "results", "confusion_matrix.png")));
const screenshots = path.join("C:", "Users", "DELL", "Pictures", "Screenshots");
const baselineConsole = new Uint8Array(await fs.readFile(path.join(screenshots, "Screenshot 2026-11-27 132111.png")));
const sweepConsole = new Uint8Array(await fs.readFile(path.join(screenshots, "Screenshot 2026-11-27 132300.png")));
const recoveryRankingConsole = new Uint8Array(await fs.readFile(path.join(screenshots, "Screenshot 2026-11-27 134219.png")));
const recoverySuccessConsole = new Uint8Array(await fs.readFile(path.join(screenshots, "Screenshot 2026-11-27 134811.png")));
const testsConsole = new Uint8Array(await fs.readFile(path.join(screenshots, "Screenshot 2026-11-27 135140.png")));
const decryptConsole = new Uint8Array(await fs.readFile(path.join(screenshots, "Screenshot 2026-11-27 135334.png")));
const deck = Presentation.create({ slideSize: { width: W, height: H } });

function rect(s, x, y, w, h, fill = C.white, line = "none") { return s.shapes.add({ geometry: "rect", position: { left: x, top: y, width: w, height: h }, fill, line: line === "none" ? { style: "solid", fill: "none", width: 0 } : { style: "solid", fill: line, width: 1 } }); }
function tx(s, value, x, y, w, h, size = 18, color = C.ink, bold = false, align = "left", italic = false) { const shape = s.shapes.add({ geometry: "textbox", position: { left: x, top: y, width: w, height: h }, fill: "none", line: { style: "solid", fill: "none", width: 0 } }); shape.text = value; shape.text.style = { fontFamily: FONT, fontSize: `${size}pt`, color, bold, italic, align, verticalAlignment: "middle" }; shape.text.insets = 0; return shape; }
function line(s, x, y, w) { s.shapes.add({ geometry: "line", position: { left: x, top: y, width: w, height: 1 }, fill: "none", line: { style: "solid", fill: C.navy, width: 2 } }); }
function header(s, title) { const size = title.length > 44 ? 27 : 31; s.background.fill = C.white; tx(s, title, 64, 38, 1120, 52, size, C.blue, true); line(s, 64, 103, 1152); }
function footer(s, number) { rect(s, 0, 686, W, 34, C.navy); tx(s, `SLIM Neural Cryptanalysis • Current-Semester Progress Report • ${number}`, 64, 694, 1120, 15, 9, C.white, false, "center"); }
function note(s, body) { s.speakerNotes.text = body; s.speakerNotes.setVisible(true); }
function table(s, x, y, widths, rows, headerRow = true, fontSize = 14) {
  const rowH = 46;
  rows.forEach((row, r) => { let xx = x; row.forEach((cell, c) => { const bg = headerRow && r === 0 ? C.navy : (r % 2 ? C.gray : C.white); rect(s, xx, y + r * rowH, widths[c], rowH, bg, C.line); tx(s, cell, xx + 12, y + r * rowH + 5, widths[c] - 24, rowH - 10, fontSize, headerRow && r === 0 ? C.white : C.ink, headerRow && r === 0, c === 0 ? "left" : "center"); xx += widths[c]; }); });
}
function bullet(s, text, x, y, w, color = C.ink, size = 17) { tx(s, "•", x, y, 20, 25, size, C.blue, true); tx(s, text, x + 26, y, w - 26, 36, size, color); }

// 1. Cover
{ const s = deck.slides.add(); s.background.fill = C.white; rect(s, 0, 0, W, 70, C.navy); rect(s, 0, 650, W, 70, C.navy);
  tx(s, "Academic Project Progress Report — Department of Computer Science & Engineering", 100, 20, 1080, 30, 16, C.white, false, "center");
  tx(s, "IIIT Kalyani", 480, 118, 320, 32, 18, C.muted, false, "center", true);
  tx(s, "Neural Cryptanalysis of Reduced-Round SLIM", 150, 188, 980, 88, 31, C.navy, true, "center");
  tx(s, "Current Semester: Verified Evaluation, Key Recovery, and Decryption", 150, 300, 980, 48, 19, C.navy, true, "center");
  line(s, 220, 370, 840);
  tx(s, "Amogh Dandotiya (1062)     •     Anshu Kumar (1067)", 190, 425, 900, 34, 20, C.ink, true, "center");
  tx(s, "Under the guidance of Prof. S K Hafizul Islam", 260, 478, 760, 30, 17, C.ink, false, "center");
  tx(s, "Companion report to the previous-semester presentation", 220, 557, 840, 28, 16, C.muted, false, "center", true);
  tx(s, "Based on Gohr (2019) and Aboushosha et al. (2020)", 310, 680, 660, 18, 11, C.white, false, "center");
  note(s, "Cover. This deck deliberately focuses on the additional work completed in the current semester."); }

// 2. Change summary
{ const s = deck.slides.add(); header(s, "What Changed Since the Previous Semester");
  table(s, 64, 148, [250, 420, 480], [
    ["Area", "Previous-semester status", "Current-semester result"],
    ["Cipher implementation", "Simplified later key schedule", "Reconstructed SLIM-style schedule and tests"],
    ["Evaluation", "Single-demo style split", "Key-disjoint training, validation, and held-out test"],
    ["Attack output", "One final round-key candidate", "Verified K1–K4 recovery for four reduced rounds"],
    ["Evidence", "Static claims and plots", "Saved JSON traces, ROC/confusion plots, benchmark sweep"],
    ["Demonstration", "Subkey-ranking demo", "Recovered-key text decryption and live dashboard"],
  ], true, 14);
  tx(s, "The result is now a reproducible reduced-round study with a verified attack trace, not only a high-accuracy classifier demo.", 90, 513, 1100, 45, 19, C.green, true, "center");
  footer(s, 2); note(s, "Comparison to the previous-semester project deck and current project records."); }

// 3. Corrected scope
{ const s = deck.slides.add(); header(s, "Current Claim and Scope");
  tx(s, "What the project demonstrates", 80, 150, 500, 30, 22, C.green, true); tx(s, "What the project does not claim", 700, 150, 430, 30, 22, C.red, true);
  const yes = ["Chosen-plaintext differential attack on 4 reduced rounds", "K1–K4 recovered and verified on a held-out pair", "Neural model compared with a transparent classical baseline", "Post-recovery decryption of short 4-round ciphertext"]; const no = ["A break of full 32-round SLIM", "Recovery of the complete 80-bit master key", "Ciphertext-only recovery of English plaintext", "A claim against every possible classical attack"];
  yes.forEach((v,i)=>bullet(s,v,80,210+i*67,510,C.ink,17)); no.forEach((v,i)=>bullet(s,v,700,210+i*67,420,C.ink,17));
  rect(s, 85, 515, 1110, 84, "#FFF5E4", "#E8BE78"); tx(s, "Why this matters: at four rounds, K5 is unused. K1–K4 are a verified equivalent reduced-round key, not the full master key.", 115, 536, 1050, 38, 18, C.amber, true, "center");
  footer(s, 3); note(s, "Scope statement. Retain this boundary when presenting results."); }

// 4. Data quality
{ const s = deck.slides.add(); header(s, "New: Key-Disjoint Dataset and Held-Out Evaluation");
  tx(s, "Each sample is a pair of 32-bit blocks encrypted under one key.", 80, 140, 950, 30, 19, C.ink);
  table(s, 80, 200, [230, 210, 310, 340], [
    ["Split", "Pairs", "Key pool", "Purpose"],
    ["Training", "20,000", "50 master keys", "Learn the differential signal"],
    ["Validation", "5,000", "Different key pool", "Choose the checkpoint"],
    ["Test", "5,000", "Held-out key pool", "Final reported result"],
  ], true, 15);
  rect(s, 110, 430, 1040, 100, C.paleBlue, C.line); tx(s, "Positive pair: P′ = P ⊕ 0x00400000.    Negative pair: the second plaintext is independent random data.", 145, 454, 970, 30, 18, C.navy, true, "center");
  tx(s, "Key-disjoint splits prevent the network from succeeding merely by memorizing training keys.", 100, 565, 1080, 30, 18, C.green, true, "center");
  footer(s, 4); note(s, "Data methodology from data/experiments.py. Metrics use the held-out key pool."); }

// 5. Gohr architecture evidence
{ const s = deck.slides.add(); header(s, "New: Paper-Aligned Neural Architecture");
  s.images.add({ blob: gohrImage, contentType: "image/jpeg", alt: "Published Gohr-style residual CNN architecture", fit: "contain", frame: { left: 330, top: 125, width: 620, height: 430 } });
  tx(s, "We used the Gohr-style residual-CNN idea: initial convolution → residual blocks → prediction head → sigmoid score.", 90, 575, 1100, 28, 17, C.ink, true, "center");
  tx(s, "Figure source: Yang et al. (2025), Fig. 3, reproducing the architecture proposed by Gohr (2019).", 185, 618, 910, 18, 10, C.muted, false, "center");
  footer(s, 5); note(s, "Figure source: Yang et al., Improving deep learning-based neural distinguisher with multiple ciphertext pairs for Speck and Simon, Scientific Reports, 2025. Gohr 2019 describes the residual CNN structure used in this project."); }

// 6. SLIM source figure
{ const s = deck.slides.add(); header(s, "New: Validated SLIM Round and Key Model");
  s.images.add({ blob: slimFigure, contentType: "image/jpeg", alt: "Original SLIM encryption figure", fit: "contain", frame: { left: 125, top: 140, width: 340, height: 410 } });
  tx(s, "Why the reconstruction mattered", 570, 165, 470, 32, 23, C.blue, true); bullet(s, "SLIM has 32 rounds, a 32-bit block, and an 80-bit master key.", 580, 230, 550); bullet(s, "Each reduced-round subkey is 16 bits. Four rounds consume K1–K4.", 580, 290, 550); bullet(s, "The first five schedule words come directly from the master key; K5 is not used in a 4-round run.", 580, 350, 550); bullet(s, "Cipher round trips and initial-key ordering are covered by automated tests.", 580, 430, 550);
  tx(s, "Source: Aboushosha et al. (2020), Fig. 2, SLIM encryption structure.", 95, 585, 440, 18, 10, C.muted, false, "center");
  footer(s, 6); note(s, "Original SLIM source figure. The project implementation aligns its reduced-round model with this Feistel structure."); }

// 7. Held-out score
{ const s = deck.slides.add(); header(s, "Four-Round Held-Out Evaluation");
  table(s, 120, 160, [350, 250, 430], [
    ["Metric", "Held-out value", "Meaning"],
    ["Accuracy", "97.50%", "Correct real-vs-random classification"],
    ["ROC-AUC", "0.9927", "Near-perfect probability ranking"],
    ["True Positive Rate", "98.76%", "Genuine differential pairs detected"],
    ["True Negative Rate", "96.24%", "Random pairs rejected"],
  ], true, 16);
  tx(s, "These are unseen keys and unseen ciphertext pairs, unlike the earlier single-demo evaluation.", 150, 425, 980, 30, 19, C.green, true, "center");
  footer(s, 7); note(s, "Held-out r4 results from results/evaluation_report.txt."); }

// 8. ROC evidence
{ const s = deck.slides.add(); header(s, "Saved Evaluation Evidence");
  s.images.add({ blob: roc, contentType: "image/png", alt: "Held-out ROC curve", fit: "contain", frame: { left: 100, top: 150, width: 500, height: 390 } });
  s.images.add({ blob: matrix, contentType: "image/png", alt: "Held-out confusion matrix", fit: "contain", frame: { left: 680, top: 150, width: 410, height: 390 } });
  tx(s, "ROC-AUC = 0.9927", 155, 566, 390, 28, 20, C.blue, true, "center"); tx(s, "TPR = 98.76%     TNR = 96.24%", 675, 566, 425, 28, 20, C.blue, true, "center");
  footer(s, 8); note(s, "Plots generated by evaluate.py using the held-out r4 test split."); }

// 9. Baseline comparison
{ const s = deck.slides.add(); header(s, "New: Neural Model Versus Classical Baseline");
  s.charts.add("bar", { position: { left: 85, top: 155, width: 690, height: 360 }, title: "Same held-out four-round test set", categories: ["Classical difference-only", "Neural CNN"], series: [{ name: "Accuracy", values: [0.8312, 0.975], fill: C.navy }, { name: "ROC-AUC", values: [0.90935712, 0.99272064], fill: "#6E9ECA" }], hasLegend: true, dataLabels: { showValue: true, numberFormatCode: "0.0%" }, yAxis: { min: 0, max: 1.05, numberFormatCode: "0%" } });
  tx(s, "Interpretation", 860, 190, 270, 30, 22, C.blue, true, "center"); bullet(s, "Neural: 97.50% accuracy", 845, 250, 320, C.ink, 17); bullet(s, "Classical baseline: 83.12%", 845, 310, 320, C.ink, 17); bullet(s, "Same test split", 845, 370, 320, C.ink, 17); tx(s, "The baseline is a transparent independent-nibble likelihood model, not every possible classical SLIM attack.", 825, 460, 370, 60, 14, C.muted, false, "center");
  footer(s, 9); note(s, "Classical comparison from results/classical_baseline_r4.json."); }

// 10. Round curve
{ const s = deck.slides.add(); header(s, "New: Rounds Versus Success Boundary");
  s.charts.add("line", { position: { left: 100, top: 145, width: 710, height: 400 }, title: "Held-out neural accuracy by reduced rounds", categories: ["r1", "r2", "r3", "r4", "r5"], series: [{ name: "Accuracy", values: [1.0, 0.9988, 0.9984, 0.975, 0.5164], fill: C.navy }], hasLegend: false, lineOptions: { smooth: false }, dataLabels: { showValue: true, numberFormatCode: "0.0%" }, yAxis: { min: 0.45, max: 1.05, numberFormatCode: "0%" } });
  tx(s, "Measured conclusion", 875, 180, 290, 30, 22, C.blue, true, "center"); bullet(s, "r1–r4: strong signal", 850, 245, 320); bullet(s, "r5: 51.64%, near chance", 850, 310, 320); bullet(s, "Attack claims stop at r4", 850, 375, 320); tx(s, "The r5 run used a smaller bounded budget, so it marks a practical boundary, not a full scaling law.", 840, 455, 350, 54, 14, C.muted, false, "center");
  footer(s, 10); note(s, "Round sweep from results/round_sweep_r1_r5.json."); }

// 11. recovery pipeline
{ const s = deck.slides.add(); header(s, "Verified Four-Round Key Recovery");
  const x = [95, 370, 645, 920]; const labels = [["1", "Rank K4", "3-round model\ntrue rank 1"], ["2", "Rank K3", "2-round model\nkeep top 16"], ["3", "Solve K1, K2", "known-plaintext\nFeistel equations"], ["4", "Verify", "held-out pair\npasses"]];
  labels.forEach((a,i)=>{ rect(s,x[i],225,205,170, i===3 ? "#EDF7EF" : C.gray, C.line); tx(s,a[0],x[i]+18,242,36,28,22,C.blue,true); tx(s,a[1],x[i]+28,286,150,28,19,C.ink,true,"center"); tx(s,a[2],x[i]+26,333,154,38,14,C.muted,false,"center"); if(i<3){ s.shapes.add({ geometry:"line", position:{left:x[i]+205,top:310,width:65,height:1},fill:"none",line:{style:"solid",fill:C.navy,width:2,endArrowType:"triangle"}}); } });
  tx(s, "Successful run: 16 chosen pairs • LLR scoring • K4 beam 1 • K3 beam 16 • 154.6 seconds on CPU", 105, 495, 1070, 30, 18, C.green, true, "center");
  footer(s, 11); note(s, "Verified recovery trace: results/key_recovery/slim_r4_pairs16_llr_beam4-1-3-16-2-1_seed20261127.json."); }

// 12. Key evidence
{ const s = deck.slides.add(); header(s, "Recovered Keys and Independent Verification");
  table(s, 180, 160, [220, 260, 260, 220], [
    ["Round key", "Recovered", "Verified", "Status"],
    ["K1", "0xE437", "0xE437", "Match"],
    ["K2", "0x9C3C", "0x9C3C", "Match"],
    ["K3", "0x2484", "0x2484", "Match"],
    ["K4", "0x0D1C", "0x0D1C", "Match"],
  ], true, 17);
  tx(s, "K4 ranked 1. K3 ranked 16 and survived the beam. K1 and K2 each satisfied all known plaintext/state equations.", 100, 455, 1080, 42, 19, C.ink, true, "center");
  rect(s, 145, 535, 990, 56, "#EDF7EF", "#ACD4B3"); tx(s, "A separate held-out plaintext/ciphertext pair verified the recovered four-round equivalent key.", 175, 550, 930, 25, 17, C.green, true, "center");
  footer(s, 12); note(s, "Exact round-key values and held-out verification from the recovery record."); }

// 13. Decryption + dashboard
{ const s = deck.slides.add(); header(s, "From Recovered Keys to Readable Text");
  rect(s, 110, 150, 1060, 78, C.paleBlue, C.line); tx(s, "Recovered keys decrypt this four-round SLIM message.", 145, 172, 990, 34, 25, C.navy, true, "center");
  tx(s, "Ciphertext blocks", 120, 285, 260, 30, 20, C.blue, true); tx(s, "45EB893C   D186D9D3   A4720F42   A944FAF4\n8EDB6B3E   746B6D6F   F25CCE05   D8FF24AA\n07F63B24   92E9EF70   B9C1E1D6   5322303A\nC4FB0005   38055C55", 120, 330, 680, 115, 18, C.ink, true);
  tx(s, "Dashboard demonstration", 860, 285, 250, 30, 20, C.blue, true, "center"); bullet(s, "Enter text", 850, 345, 275); bullet(s, "Encrypt with recovered key", 850, 400, 295); bullet(s, "Decrypt live", 850, 455, 275);
  tx(s, "This is normal post-recovery decryption, not ciphertext-only English recovery.", 125, 570, 1030, 25, 16, C.amber, true, "center");
  footer(s, 13); note(s, "Text demonstration record: results/text_recovery_demo.json. Dashboard: web_dashboard.py."); }

// 14. saved console evidence
{ const s = deck.slides.add(); header(s, "Saved Benchmark Console Outputs");
  s.images.add({ blob: baselineConsole, contentType: "image/png", alt: "Classical baseline JSON output", fit: "contain", frame: { left: 75, top: 155, width: 525, height: 175 } });
  s.images.add({ blob: sweepConsole, contentType: "image/png", alt: "Round sweep terminal output", fit: "contain", frame: { left: 650, top: 155, width: 555, height: 175 } });
  tx(s, "Classical baseline report", 140, 355, 400, 28, 21, C.blue, true, "center");
  tx(s, "Round-sweep report", 715, 355, 400, 28, 21, C.blue, true, "center");
  tx(s, "The stored output confirms 83.12% baseline accuracy and a clear neural boundary: r4 = 97.50%, r5 = 51.64%.", 100, 465, 1080, 42, 19, C.ink, true, "center");
  tx(s, "Files: results/classical_baseline_r4.json and results/round_sweep_r1_r5.json", 210, 545, 860, 22, 13, C.muted, false, "center");
  footer(s, 14); note(s, "User-provided console screenshots from classical_baseline.py and benchmark_rounds.py. The displayed values agree with the saved result files."); }

// 15. recovery ranking console
{ const s = deck.slides.add(); header(s, "Recovery Search Console Trace");
  s.images.add({ blob: recoveryRankingConsole, contentType: "image/png", alt: "Terminal evidence showing all 65536 K4 candidates ranked and K4 selected at rank 1", fit: "contain", frame: { left: 72, top: 125, width: 1135, height: 510 } });
  tx(s, "The recovery program scores all 65,536 possible 16-bit K4 values, then carries the strongest branch into K3 recovery.", 115, 640, 1050, 22, 15, C.muted, false, "center");
  footer(s, 15); note(s, "User-provided console screenshot from run_key_recovery.py. It documents exhaustive vectorized scoring for the K4 stage."); }

// 16. key-match console
{ const s = deck.slides.add(); header(s, "Exact Key-Match Console Output");
  s.images.add({ blob: recoverySuccessConsole, contentType: "image/png", alt: "Terminal evidence that recovered K1 through K4 equal the true round keys", fit: "contain", frame: { left: 90, top: 125, width: 1100, height: 500 } });
  tx(s, "The run ends with all four recovered round keys matching the verification keys and saves a machine-readable trace.", 100, 640, 1080, 22, 15, C.green, true, "center");
  footer(s, 16); note(s, "User-provided successful terminal output from run_key_recovery.py. The recovery record is saved at results/key_recovery/slim_r4_pairs16_llr_beam4-1-3-16-2-1_seed20261127.json."); }

// 17. correctness and decryption console
{ const s = deck.slides.add(); header(s, "Automated Tests and Post-Recovery Decryption");
  tx(s, "Cipher and attack regression tests", 150, 145, 980, 28, 21, C.blue, true, "center");
  s.images.add({ blob: testsConsole, contentType: "image/png", alt: "Pytest output with 11 passed", fit: "contain", frame: { left: 210, top: 190, width: 860, height: 115 } });
  tx(s, "Verified text decryption after four-round key recovery", 150, 355, 980, 28, 21, C.blue, true, "center");
  s.images.add({ blob: decryptConsole, contentType: "image/png", alt: "Terminal output showing recovered keys decrypt a four round SLIM message", fit: "contain", frame: { left: 180, top: 400, width: 920, height: 150 } });
  tx(s, "The test suite validates the cipher behavior; the text demo validates the recovered reduced-round key path.", 125, 585, 1030, 28, 16, C.ink, true, "center");
  footer(s, 17); note(s, "User-provided console screenshots from python -m pytest tests -q and text_recovery_demo.py. The test output reports 11 passed; text recovery saved results/text_recovery_demo.json."); }

// 18. reproducibility protocol
{ const s = deck.slides.add(); header(s, "Reproducibility Protocol");
  table(s, 95, 150, [250, 420, 420], [
    ["Stage", "Control", "Saved evidence"],
    ["Dataset", "Separate master-key pools for training, validation and test", "Dataset metadata and fixed seed"],
    ["Evaluation", "Held-out r4 split with 5,000 cipher pairs", "ROC curve, confusion matrix and metrics"],
    ["Comparison", "Classical and neural models use the same test split", "classical_baseline_r4.json"],
    ["Recovery", "Fixed seed, 16 chosen pairs, LLR scoring and beam widths", "Complete key-recovery JSON trace"],
  ], true, 15);
  rect(s, 130, 490, 1020, 68, C.paleBlue, C.line);
  tx(s, "Each reported result links to a command, a fixed configuration, and a saved output record.", 165, 510, 950, 30, 19, C.navy, true, "center");
  footer(s, 18); note(s, "Reproducibility protocol distilled from the project experiment runner, benchmark scripts and saved records."); }

// 19. evidence map
{ const s = deck.slides.add(); header(s, "Experiment Evidence Map");
  table(s, 70, 145, [260, 545, 335], [
    ["Experiment", "Command", "Evidence"],
    ["Regression tests", "python -m pytest tests -q", "11 passed"],
    ["Round sweep", "python benchmark_rounds.py", "round_sweep_r1_r5.json"],
    ["Key recovery", "python run_key_recovery.py --pairs 16 ...", "K1-K4 match trace"],
    ["Text decryption", "python text_recovery_demo.py", "text_recovery_demo.json"],
  ], true, 14);
  tx(s, "The commands are intentionally short: an evaluator can reproduce the core checks without retraining every model.", 125, 445, 1030, 32, 18, C.ink, true, "center");
  rect(s, 170, 520, 940, 52, "#EDF7EF", "#ACD4B3");
  tx(s, "Evidence connects the figures, terminal traces, and stored JSON files used throughout this report.", 200, 535, 880, 24, 16, C.green, true, "center");
  footer(s, 19); note(s, "Commands and saved evidence files available at the repository root. This slide lets an evaluator reproduce the key checks quickly."); }

// 20 conclusion
{ const s = deck.slides.add(); header(s, "Current Semester Contribution");
  bullet(s, "Corrected the cipher/key model and added automated round-trip and split-isolation tests.", 95, 155, 1060, C.ink, 18);
  bullet(s, "Replaced demo-style evaluation with reproducible key-disjoint training, validation, and held-out testing.", 95, 225, 1060, C.ink, 18);
  bullet(s, "Added a classical baseline, a measured r1–r5 boundary, and saved evaluation evidence.", 95, 295, 1060, C.ink, 18);
  bullet(s, "Recovered and verified K1–K4 for the reduced four-round cipher, then decrypted a text message.", 95, 365, 1060, C.ink, 18);
  rect(s, 110, 485, 1060, 82, C.navy); tx(s, "Defensible conclusion: verified chosen-plaintext key recovery for four reduced SLIM rounds — not a break of full 32-round SLIM.", 150, 505, 980, 44, 19, C.white, true, "center");
  footer(s, 20); note(s, "Final summary. Emphasize the verified four-round scope and honest full-cipher limitation."); }

await (await PresentationFile.exportPptx(deck)).save(draft);
const { finalizePresentation } = await import(pathToFileURL(path.join(skillRoot, "container_tools", "artifact_tool_utils.mjs")).href);
const result = await finalizePresentation({ workspaceDir: root, candidatePath: draft, finalPath, pythonExecutable: process.env.RUNTIME_PYTHON, integrityValidatorPath: path.join(skillRoot, "container_tools", "inspect_presentation_package_integrity.py"), layoutValidatorPath: path.join(skillRoot, "container_tools", "inspect_presentation_layout_geometry.py"), layoutArgs: ["--expected-slide-size-emu", "12192000,6858000", "--validate-heading-fit"], requiredNativeTableOwnerSlides: [], requiredNativeChartOwnerSlides: [9, 10], materializeLiteralChartWorkbooks: true, fontPolicy: { basis: "design", families: [FONT] }, verifyArtifactToolImport: true, receiptPath: path.join(buildDir, "current_semester_progress_validation.json") });
console.log(JSON.stringify({ finalPath, result }, null, 2));

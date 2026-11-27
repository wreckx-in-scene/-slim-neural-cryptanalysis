import fs from "node:fs/promises";
import path from "node:path";
import { pathToFileURL } from "node:url";
import { Presentation, PresentationFile } from "@oai/artifact-tool";

const workspace = process.cwd();
const skill = "C:/Users/DELL/.codex/plugins/cache/openai-primary-runtime/presentations/26.1123.11515/skills/presentations";
const outDir = path.join(workspace, "output", "presentation");
const buildDir = path.join(workspace, ".slides-build");
const draft = path.join(buildDir, "slim_cryptanalysis_draft.pptx");
const finalPath = path.join(outDir, "SLIM_Neural_Cryptanalysis_Amogh_Anshu.pptx");
await fs.mkdir(outDir, { recursive: true });
await fs.mkdir(buildDir, { recursive: true });
// Embed paper figures as bytes so the exported PowerPoint remains self-contained.
const slimFigureBytes = new Uint8Array(await fs.readFile(path.join(workspace, "assets", "papers", "slim-figure2-top-05.jpg")));
const gohrFigureBytes = new Uint8Array(await fs.readFile(path.join(workspace, "assets", "papers", "gohr-network-figure.jpg")));

const W = 1280, H = 720;
const C = { navy: "#071A33", blue: "#1666C5", cyan: "#32B6E8", mint: "#3DCC91", gold: "#F3B33D", ink: "#10233D", slate: "#5E7187", pale: "#EAF3FB", white: "#FFFFFF", red: "#E65A5A", line: "#B8CAE0" };
const FONT = "Arial";
const presentation = Presentation.create({ slideSize: { width: W, height: H } });

function box(slide, x, y, w, h, fill = "none", radius = 0, line = "none") {
  return slide.shapes.add({ geometry: radius ? "roundRect" : "rect", position: { left: x, top: y, width: w, height: h }, fill, line: line === "none" ? { style: "solid", fill: "none", width: 0 } : { style: "solid", fill: line, width: 1 }, borderRadius: radius ? "rounded-xl" : undefined });
}
function text(slide, value, x, y, w, h, size = 20, color = C.ink, bold = false, align = "left") {
  const s = slide.shapes.add({ geometry: "textbox", position: { left: x, top: y, width: w, height: h }, fill: "none", line: { style: "solid", fill: "none", width: 0 } });
  s.text = value;
  s.text.style = { fontFamily: FONT, fontSize: `${size}pt`, color, bold, align, verticalAlignment: "middle" };
  s.text.insets = 0;
  return s;
}
function title(slide, value, subtitle = "") {
  text(slide, value, 70, 42, 1000, 54, 30, C.ink, true);
  if (subtitle) text(slide, subtitle, 72, 98, 960, 30, 14, C.slate);
  // PPTX exporters require a positive bounding box even for a horizontal line.
  slide.shapes.add({ geometry: "line", position: { left: 70, top: 132, width: 1140, height: 1 }, fill: "none", line: { style: "solid", fill: C.line, width: 1 } });
}
function footer(slide, n) { text(slide, `Neural Cryptanalysis of Reduced-Round SLIM   •   ${n}`, 70, 680, 1140, 18, 9, C.slate, false, "right"); }
function bullet(slide, value, x, y, w, color = C.ink, size = 18) { text(slide, "•", x, y, 20, 24, size, C.blue, true); text(slide, value, x + 26, y, w - 26, 34, size, color); }
function arrow(slide, x1, y1, x2, y2, color = C.blue) {
  // Normalize the bounding box: the PPTX exporter rejects zero/negative extents.
  slide.shapes.add({ geometry: "line", position: { left: Math.min(x1, x2), top: Math.min(y1, y2), width: Math.max(1, Math.abs(x2 - x1)), height: Math.max(1, Math.abs(y2 - y1)) }, fill: "none", line: { style: "solid", fill: color, width: 2, endArrowType: "triangle" } });
}
function note(slide, value) { slide.speakerNotes.text = value; slide.speakerNotes.setVisible(true); }
function addPill(slide, label, x, y, w, color) { box(slide, x, y, w, 36, color, 1); text(slide, label, x + 8, y + 4, w - 16, 26, 13, C.white, true, "center"); }

// 1 Cover
{ const s = presentation.slides.add(); s.background.fill = C.navy;
  box(s, 0, 0, W, H, C.navy); box(s, 820, 0, 460, H, "#0E315B");
  text(s, "NEURAL CRYPTANALYSIS", 74, 98, 620, 42, 19, C.cyan, true);
  text(s, "of Reduced-Round\nSLIM-32/80", 72, 156, 690, 180, 39, C.white, true);
  text(s, "Verified four-round round-key recovery using neural distinguishers, beam search, and Feistel equations", 75, 360, 650, 72, 20, "#D5E6F5");
  addPill(s, "7th Semester Academic Project", 74, 478, 270, C.blue);
  text(s, "Amogh Dandotiya (1062)\nAnshu Kumar (1067)", 74, 550, 370, 62, 19, C.white, true);
  text(s, "Under the guidance of\nS K Hafizul Islam", 74, 625, 360, 42, 15, "#B8D8F0");
  // Decorative but conceptual bit stream.
  for (let i = 0; i < 7; i++) { box(s, 870 + (i % 3) * 110, 120 + Math.floor(i / 3) * 110, 70, 70, i === 4 ? C.mint : "#174878", 1); text(s, i === 4 ? "K" : "01", 880 + (i % 3) * 110, 140 + Math.floor(i / 3) * 110, 50, 26, 20, C.white, true, "center"); }
  text(s, "32-bit blocks\n80-bit key\n4-round attack", 860, 510, 260, 90, 21, C.white, true, "center");
  note(s, "Project cover. Figures and numerical results are described in later slides."); }

// 2 Executive summary
{ const s = presentation.slides.add(); s.background.fill = C.white; title(s, "Project in one slide", "What we demonstrate and what we do not claim");
  text(s, "Verified result", 72, 170, 260, 32, 20, C.blue, true);
  text(s, "Recovered K1–K4 for a 4-round reduced SLIM cipher and verified the result on a held-out plaintext/ciphertext pair.", 72, 250, 520, 188, 23, C.ink, true);
  box(s, 650, 170, 500, 315, C.pale, 1, C.line);
  const metrics = [["97.50%", "held-out r4 accuracy"], ["0.9927", "ROC-AUC"], ["154.6 s", "verified recovery time"], ["4 / 4", "round keys recovered"]];
  metrics.forEach((m, i) => { const x = 685 + (i % 2) * 230, y = 205 + Math.floor(i / 2) * 130; text(s, m[0], x, y, 190, 38, 28, i === 3 ? C.mint : C.blue, true, "center"); text(s, m[1], x, y + 48, 190, 34, 13, C.slate, false, "center"); });
  box(s, 72, 545, 1078, 78, "#FFF7E5", 1, "#F3D08A"); text(s, "Scope: chosen-plaintext recovery on 4 reduced rounds. This work does not claim a break of full 32-round SLIM or recovery of the entire 80-bit master key.", 95, 563, 1030, 40, 18, "#6A4B10", true);
  footer(s, 2); note(s, "Results: project experiment records in results/evaluation_report.txt and results/key_recovery/slim_r4_pairs16_llr_beam4-1-3-16-2-1_seed20261127.json."); }

// 3 Cipher
{ const s = presentation.slides.add(); s.background.fill = C.white; title(s, "SLIM-32/80 and the reduced-round target", "A 32-bit Feistel cipher with an 80-bit master key");
  text(s, "Full SLIM", 74, 165, 250, 30, 20, C.blue, true); text(s, "32 rounds", 74, 207, 260, 42, 30, C.ink, true); text(s, "32-bit block\n80-bit master key", 74, 275, 250, 58, 18, C.slate);
  // Feistel diagram adapted from paper.
  box(s, 360, 178, 140, 60, C.pale, 1, C.line); text(s, "Lᵢ", 360, 192, 140, 28, 22, C.ink, true, "center");
  box(s, 360, 338, 140, 60, C.pale, 1, C.line); text(s, "Rᵢ", 360, 352, 140, 28, 22, C.ink, true, "center");
  box(s, 610, 315, 190, 100, "#E3F2FD", 1, C.blue); text(s, "F(Rᵢ, Kᵢ)\nXOR → S-box → P-box", 620, 332, 170, 56, 17, C.ink, true, "center");
  box(s, 910, 210, 160, 60, "#EAF8F1", 1, C.mint); text(s, "Lᵢ₊₁ = Rᵢ", 920, 226, 140, 25, 16, C.ink, true, "center");
  box(s, 910, 365, 220, 60, "#EAF8F1", 1, C.mint); text(s, "Rᵢ₊₁ = Lᵢ ⊕ F", 920, 381, 200, 25, 16, C.ink, true, "center");
  arrow(s, 500, 368, 610, 365); arrow(s, 500, 208, 910, 240); arrow(s, 800, 365, 910, 395); arrow(s, 430, 238, 430, 338, C.slate);
  // Original paper figure replaces the simplified sketch for the presentation.
  box(s, 335, 150, 810, 340, C.white);
  text(s, "Original SLIM encryption structure", 380, 195, 280, 34, 21, C.blue, true);
  text(s, "Feistel rounds combine XOR, four S-boxes,\nand the permutation layer.", 380, 250, 280, 58, 17, C.ink);
  s.images.add({ blob: slimFigureBytes, contentType: "image/jpeg", alt: "Top portion of the original SLIM encryption figure", fit: "contain", frame: { left: 760, top: 150, width: 250, height: 340 } });
  text(s, "Fig. 2, Aboushosha et al. (2020)", 735, 470, 315, 18, 10, C.slate, false, "center");
  box(s, 72, 510, 1055, 94, C.pale, 1, C.line); text(s, "Our attack uses only rounds 1–4. It therefore recovers K1–K4, the 64 key bits used by the reduced cipher. K5 remains unused at four rounds.", 96, 535, 1008, 44, 19, C.ink, true);
  footer(s, 3); note(s, "Adapted from the SLIM round structure in Aboushosha et al., 'SLIM: A Lightweight Block Cipher for Internet of Health Things', IEEE Access, 2020, Fig. 2."); }

// 4 Differential model
{ const s = presentation.slides.add(); s.background.fill = C.white; title(s, "Chosen-plaintext differential model", "Synthetic random blocks isolate cipher structure from language patterns");
  const xs = [75, 330, 585, 840]; const labels = ["Choose P", "Construct P′", "Encrypt both", "Observe C, C′"]; const subs = ["random 32-bit block", "P′ = P ⊕ 0x00400000", "same 4-round key", "ciphertext pair"];
  xs.forEach((x, i) => { box(s, x, 210, 180, 105, i === 1 ? "#E3F2FD" : C.pale, 1, C.line); text(s, labels[i], x + 12, 226, 156, 28, 18, C.ink, true, "center"); text(s, subs[i], x + 12, 264, 156, 35, 13, C.slate, false, "center"); if (i < 3) arrow(s, x + 180, 262, xs[i + 1], 262); });
  text(s, "Real class", 125, 390, 170, 28, 18, C.mint, true); text(s, "Related pair created with the fixed XOR difference", 125, 424, 360, 30, 17, C.ink);
  text(s, "Random class", 665, 390, 180, 28, 18, C.red, true); text(s, "Two unrelated random plaintext blocks", 665, 424, 360, 30, 17, C.ink);
  box(s, 74, 514, 1056, 74, "#F4F8FC", 1, C.line); text(s, "Why synthetic data? Every 32-bit pattern is a valid cipher block. Uniform random plaintexts prevent the network from learning English, formatting, or dataset-specific patterns.", 95, 534, 1014, 32, 18, C.ink, true);
  footer(s, 4); note(s, "Differential cryptanalysis setting. The input difference is ΔP = 0x00400000. See Biham and Shamir differential cryptanalysis; methodology adapted to neural distinguishers from Gohr 2019."); }

// 5 CNN
{ const s = presentation.slides.add(); s.background.fill = C.white; title(s, "Neural distinguisher", "A residual CNN scores whether a ciphertext pair retains the reduced-round differential fingerprint");
  const steps = [["64 bits", "C_L, C_R, C′_L, C′_R"], ["4 × 16", "reshape into words"], ["32 filters", "1D convolution"], ["10 blocks", "residual refinement"], ["0 to 1", "real-pair probability"]];
  steps.forEach((a, i) => { const x = 66 + i * 230; box(s, x, 220, 170, 115, i === 4 ? "#EAF8F1" : C.pale, 1, i === 4 ? C.mint : C.line); text(s, a[0], x + 12, 238, 146, 30, 21, C.ink, true, "center"); text(s, a[1], x + 12, 280, 146, 30, 14, C.slate, false, "center"); if (i < 4) arrow(s, x + 170, 277, x + 228, 277); });
  box(s, 70, 415, 520, 150, "#F4F8FC", 1, C.line); text(s, "Why residual blocks?", 94, 434, 360, 30, 18, C.blue, true); text(s, "Each block learns a correction F(x), then preserves existing information with x + F(x). This lets deeper layers refine features without losing useful bit relations.", 94, 494, 470, 64, 14, C.ink);
  box(s, 660, 415, 480, 150, "#F4F8FC", 1, C.line); text(s, "What the network learns", 684, 434, 380, 30, 18, C.blue, true); text(s, "Not English and not a direct plaintext mapping. It learns statistical relationships caused by SLIM's S-box, P-box, and incomplete diffusion after four rounds.", 684, 494, 430, 64, 14, C.ink);
  // Published reproduction of the Gohr-style residual CNN architecture.
  box(s, 55, 155, 1170, 470, C.white);
  s.images.add({ blob: gohrFigureBytes, contentType: "image/jpeg", alt: "Gohr neural-network architecture", fit: "contain", frame: { left: 250, top: 160, width: 780, height: 455 } });
  text(s, "Gohr-style residual CNN: initial convolution → 10 residual blocks → prediction head → sigmoid", 115, 625, 1050, 20, 13, C.ink, true, "center");
  text(s, "Fig. 3 in Yang et al. (2025), reproducing the architecture proposed by Gohr (2019)", 210, 651, 860, 14, 9, C.slate, false, "center");
  footer(s, 5); note(s, "Architecture adapted from Gohr, 'Improving Attacks on Round-Reduced Speck32/64 Using Deep Learning', CRYPTO 2019. Project model: models/distinguisher.py."); }

// 6 Before after
{ const s = presentation.slides.add(); s.background.fill = C.white; title(s, "From prototype to verified reduced-round attack", "What changed during the semester");
  const rows = [["Cipher", "Simplified later key schedule", "Reconstructed SLIM-style schedule + tests"], ["Evaluation", "Single demo-style result", "Key-disjoint train, validation, and test splits"], ["Recovery", "One final 16-bit subkey", "K1–K4 verified for four rounds"], ["Search", "Slow / greedy ranking", "Vectorized scoring + K3 beam search"], ["Evidence", "Static plots and claims", "JSON records, tests, README, live dashboard"]];
  text(s, "Before", 428, 166, 260, 28, 19, C.red, true, "center"); text(s, "Current", 830, 166, 260, 28, 19, C.mint, true, "center");
  rows.forEach((r, i) => { const y = 210 + i * 75; text(s, r[0], 82, y + 12, 180, 25, 16, C.ink, true); box(s, 300, y, 350, 55, "#FFF4F3", 1, "#F3BBB5"); text(s, r[1], 317, y + 10, 318, 35, 14, C.ink); box(s, 700, y, 470, 55, "#EEF9F4", 1, "#A9DEC5"); text(s, r[2], 717, y + 10, 438, 35, 14, C.ink); });
  footer(s, 6); note(s, "Comparison based on project status report prior to current semester and current project documentation in docs/results_summary.md."); }

// 7 Data
{ const s = presentation.slides.add(); s.background.fill = C.white; title(s, "Reproducible evaluation with unseen keys", "The held-out score measures generalization instead of key memorization");
  const data = [["Training", "20,000 pairs", "50 unique master keys", C.blue], ["Validation", "5,000 pairs", "different key pool", C.gold], ["Test", "5,000 pairs", "held out until final evaluation", C.mint]];
  data.forEach((d, i) => { const x = 92 + i * 370; box(s, x, 205, 305, 215, "#F7FAFD", 1, C.line); box(s, x, 205, 305, 10, d[3]); text(s, d[0], x + 28, 242, 250, 30, 22, C.ink, true, "center"); text(s, d[1], x + 28, 290, 250, 32, 25, d[3], true, "center"); text(s, d[2], x + 28, 343, 250, 35, 15, C.slate, false, "center"); });
  text(s, "Key pools are non-overlapping", 358, 486, 565, 30, 23, C.blue, true, "center"); text(s, "Training keys ∩ validation keys ∩ test keys = ∅", 285, 530, 710, 34, 21, C.ink, true, "center");
  footer(s, 7); note(s, "Project methodology: data/experiments.py and docs/project_log.md. Held-out metrics from results/evaluation_report.txt."); }

// 8 Recovery
{ const s = presentation.slides.add(); s.background.fill = C.white; title(s, "Four-round key recovery pipeline", "Neural ranking removes the outer rounds; known-plaintext Feistel equations finish the inner keys");
  const steps = [["1", "Rank K4", "3-round model\ntrue rank 1"], ["2", "Rank K3", "2-round model\nkeep top 16"], ["3", "Solve K1, K2", "exact Feistel\nequations"], ["4", "Verify", "held-out pair\npasses"]];
  steps.forEach((a, i) => { const x = 90 + i * 285; box(s, x, 220, 220, 172, i === 3 ? "#EAF8F1" : C.pale, 1, i === 3 ? C.mint : C.line); text(s, a[0], x + 18, 238, 36, 32, 24, C.blue, true); text(s, a[1], x + 30, 283, 160, 30, 20, C.ink, true, "center"); text(s, a[2], x + 30, 330, 160, 38, 15, C.slate, false, "center"); if (i < 3) arrow(s, x + 220, 306, x + 280, 306); });
  box(s, 135, 500, 1010, 70, "#F4F8FC", 1, C.line); text(s, "Successful run: 16 chosen pairs • LLR scoring • K4 beam 1 • K3 beam 16 • K1–K4 verified in 154.6 s on CPU", 160, 520, 960, 28, 18, C.ink, true, "center");
  footer(s, 8); note(s, "Recovery result: results/key_recovery/slim_r4_pairs16_llr_beam4-1-3-16-2-1_seed20261127.json. Neural key-search methodology adapted from Gohr 2019 and later wrong-key response-profile work."); }

// 9 endgame math
{ const s = presentation.slides.add(); s.background.fill = C.white; title(s, "Exact chosen-plaintext endgame", "After peeling K4 and K3, the remaining two Feistel round keys follow directly from known states");
  box(s, 105, 190, 1070, 145, "#F4F8FC", 1, C.line); text(s, "L₂ = L₀ ⊕ F(R₀, K₁)", 150, 218, 450, 45, 28, C.blue, true, "center"); text(s, "R₂ = R₀ ⊕ F(L₂, K₂)", 650, 218, 450, 45, 28, C.blue, true, "center");
  text(s, "Known from the chosen-plaintext attack", 320, 295, 640, 25, 15, C.slate, false, "center");
  bullet(s, "For each 16-bit candidate K1, test whether the first equation holds across all samples.", 155, 405, 900, C.ink, 19);
  bullet(s, "Repeat independently for K2 using the second equation.", 155, 456, 900, C.ink, 19);
  bullet(s, "On the correct K3 branch, K1 and K2 match all 32 plaintext/state samples.", 155, 507, 900, C.ink, 19);
  footer(s, 9); note(s, "Derived from the SLIM Feistel structure. Equations implemented in key_recovery.py::recover_initial_two_subkeys_exact."); }

// 10 Results chart
{ const s = presentation.slides.add(); s.background.fill = C.white; title(s, "Distinguisher signal collapses at five rounds", "Held-out accuracy across separately trained reduced-round models");
  s.charts.add("line", { position: { left: 88, top: 175, width: 690, height: 390 }, title: "Held-out accuracy", categories: ["r1", "r2", "r3", "r4", "r5"], series: [{ name: "Neural distinguisher", values: [1.0, 0.9988, 0.9984, 0.975, 0.5164], fill: C.blue }], hasLegend: false, lineOptions: { smooth: false }, dataLabels: { showValue: true, numberFormatCode: "0.0%" }, yAxis: { min: 0.45, max: 1.05, numberFormatCode: "0%" } });
  box(s, 840, 205, 300, 250, "#FFF7E5", 1, "#F3D08A"); text(s, "Interpretation", 870, 228, 240, 30, 19, "#6A4B10", true, "center"); text(s, "r1–r4 retain a strong differential signal.\n\nr5 reaches 51.64% accuracy and 0.5317 AUC in the bounded experiment, close to chance.", 870, 310, 240, 122, 15, C.ink, false, "center");
  footer(s, 10); note(s, "Data: results/round_sweep_r1_r5.json. The r5 run uses 10,000/2,500/2,500 train/validation/test samples and 10 CPU epochs; r1–r4 use stored experiment configurations."); }

// 11 classical baseline
{ const s = presentation.slides.add(); s.background.fill = C.white; title(s, "Neural model beats our classical baseline", "Same held-out 4-round test set");
  s.charts.add("bar", { position: { left: 75, top: 175, width: 700, height: 360 }, title: "Accuracy and ROC-AUC", categories: ["Classical difference-only", "Neural CNN"], series: [{ name: "Accuracy", values: [0.8312, 0.975], fill: C.blue }, { name: "ROC-AUC", values: [0.90935712, 0.99272064], fill: C.mint }], hasLegend: true, dataLabels: { showValue: true, numberFormatCode: "0.0%" }, yAxis: { min: 0, max: 1.05, numberFormatCode: "0%" } });
  box(s, 830, 200, 315, 270, C.pale, 1, C.line); text(s, "Honest interpretation", 858, 225, 260, 30, 18, C.blue, true, "center"); text(s, "The neural network beats our transparent difference-only Naive Bayes baseline.\n\nThis does not prove it beats every possible classical SLIM attack.", 860, 300, 255, 128, 15, C.ink, false, "center");
  footer(s, 11); note(s, "Data: results/classical_baseline_r4.json and results/round_sweep_r1_r5.json. Classical baseline implementation: classical_baseline.py."); }

// 12 figures
{ const s = presentation.slides.add(); s.background.fill = C.white; title(s, "Held-out evaluation evidence", "Saved plots from the reproducible four-round experiment");
  s.images.add({ path: path.join(workspace, "results", "roc_curve.png"), alt: "ROC curve for held-out r4 distinguisher", fit: "contain", position: { left: 80, top: 165, width: 540, height: 390 }, geometry: "roundRect", borderRadius: "rounded-xl" });
  s.images.add({ path: path.join(workspace, "results", "confusion_matrix.png"), alt: "Confusion matrix for held-out r4 distinguisher", fit: "contain", position: { left: 660, top: 165, width: 480, height: 390 }, geometry: "roundRect", borderRadius: "rounded-xl" });
  text(s, "Accuracy 97.50% • TPR 98.76% • TNR 96.24% • ROC-AUC 0.9927", 150, 585, 980, 30, 18, C.ink, true, "center");
  footer(s, 12); note(s, "Visual evidence generated by evaluate.py from the held-out key-disjoint test split. See results/evaluation_report.txt."); }

// 13 demo
{ const s = presentation.slides.add(); s.background.fill = C.white; title(s, "From recovered key to readable text", "The dashboard demonstrates normal four-round decryption after key recovery");
  box(s, 100, 180, 1080, 100, C.pale, 1, C.line); text(s, "Recovered keys decrypt this four-round SLIM message.", 130, 207, 1020, 40, 25, C.ink, true, "center");
  text(s, "Ciphertext blocks", 110, 340, 250, 28, 19, C.blue, true); text(s, "45EB893C   D186D9D3   A4720F42   A944FAF4\n8EDB6B3E   746B6D6F   F25CCE05   D8FF24AA\n07F63B24   92E9EF70   B9C1E1D6   5322303A\nC4FB0005   38055C55", 110, 380, 700, 100, 18, C.ink, true);
  box(s, 855, 340, 285, 165, "#EAF8F1", 1, C.mint); text(s, "Live dashboard lab", 880, 365, 235, 26, 18, C.mint, true, "center"); text(s, "Enter a message\nEncrypt with recovered key\nDecrypt live", 880, 425, 235, 60, 14, C.ink, false, "center");
  box(s, 105, 545, 1030, 56, "#FFF7E5", 1, "#F3D08A"); text(s, "This is post-recovery decryption. It is not ciphertext-only cracking and does not decrypt full 32-round SLIM.", 130, 560, 980, 25, 16, "#6A4B10", true, "center");
  footer(s, 13); note(s, "Text demonstration data: results/text_recovery_demo.json. Dashboard: web_dashboard.py. The limitation statement is essential to the project claim."); }

// 14 limitations
{ const s = presentation.slides.add(); s.background.fill = C.white; title(s, "Scope, limitations, and next steps", "The contribution is useful precisely because its boundary is explicit");
  text(s, "Supported by the project", 90, 184, 450, 28, 20, C.mint, true); text(s, "Not claimed", 720, 184, 350, 28, 20, C.red, true);
  const good = ["Chosen-plaintext key recovery for 4 reduced rounds", "Verified recovery of K1–K4", "Held-out neural evaluation and classical baseline", "Post-recovery decryption of 4-round ciphertext"];
  const bad = ["Break of full 32-round SLIM", "Complete 80-bit master-key recovery", "Ciphertext-only recovery of English plaintext", "A universal best neural architecture"];
  good.forEach((v, i) => bullet(s, v, 90, 240 + i * 62, 480, C.ink, 17)); bad.forEach((v, i) => bullet(s, v, 720, 240 + i * 62, 410, C.ink, 17));
  box(s, 90, 535, 1040, 65, C.pale, 1, C.line); text(s, "Next research step: repeat the full r4 recovery over many independent keys, then investigate stronger r5 distinguishers through data, input-difference, and model improvements.", 115, 550, 990, 30, 17, C.ink, true, "center");
  footer(s, 14); note(s, "Project limitations from docs/results_summary.md and docs/project_log.md."); }

// 15 references
{ const s = presentation.slides.add(); s.background.fill = C.white; title(s, "References", "Core sources and project evidence");
  const refs = [
    "[1] B. Aboushosha et al., “SLIM: A Lightweight Block Cipher for Internet of Health Things,” IEEE Access, 2020. DOI: 10.1109/ACCESS.2020.3036589.",
    "[2] A. Gohr, “Improving Attacks on Round-Reduced Speck32/64 Using Deep Learning,” CRYPTO, 2019. IACR ePrint 2019/037.",
    "[3] N. Sugio et al., “On the Resistance of New Lightweight Block Ciphers Against Differential Cryptanalysis,” 2023. SLIM key-schedule reconstruction and analysis.",
    "[4] “Enhancing Differential-Neural Cryptanalysis,” IACR ePrint 2021/719. Wrong-key response profiles.",
    "[5] Project artifacts: docs/results_summary.md, results/round_sweep_r1_r5.json, results/classical_baseline_r4.json, and the verified key-recovery record."
  ];
  refs.forEach((r, i) => { box(s, 80, 170 + i * 84, 1110, 62, i % 2 ? "#F7FAFD" : C.white, 1, C.line); text(s, r, 102, 184 + i * 84, 1060, 36, 15, C.ink); });
  text(s, "Thank you", 80, 615, 1110, 45, 30, C.blue, true, "center"); footer(s, 15); note(s, "References are visible for academic presentation. Speaker notes on individual slides identify the relevant source."); }

await (await PresentationFile.exportPptx(presentation)).save(draft);

const { finalizePresentation } = await import(pathToFileURL(path.join(skill, "container_tools", "artifact_tool_utils.mjs")).href);
const runtimePython = process.env.RUNTIME_PYTHON;
const result = await finalizePresentation({
  workspaceDir: workspace,
  candidatePath: draft,
  finalPath,
  pythonExecutable: runtimePython,
  integrityValidatorPath: path.join(skill, "container_tools", "inspect_presentation_package_integrity.py"),
  layoutValidatorPath: path.join(skill, "container_tools", "inspect_presentation_layout_geometry.py"),
  layoutArgs: ["--expected-slide-size-emu", "12192000,6858000", "--validate-heading-fit"],
  requiredNativeTableOwnerSlides: [],
  requiredNativeChartOwnerSlides: [10, 11],
  // These charts originate from literal project measurements, so create portable
  // embedded-workbook snapshots during finalization.
  materializeLiteralChartWorkbooks: true,
  fontPolicy: { basis: "design", families: [FONT] },
  verifyArtifactToolImport: true,
  receiptPath: path.join(buildDir, "validation.json"),
});
console.log(JSON.stringify({ finalPath, result }, null, 2));

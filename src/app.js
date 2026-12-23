const $ = (id) => document.getElementById(id);
const colors = { response: "#244bcc", uplift: "#c85e24", random: "#75839c" };
const names = { response: "Response", uplift: "Uplift", random: "Random" };
const policies = Object.keys(colors);
const num = (x) => Math.round(x).toLocaleString("en-US");
const money = (x) => (x < 0 ? "−" : "") + "$" + num(Math.abs(x));
const fmt = (x) => x.toFixed(1);
const pct = (x) => (100 * x).toFixed(3) + "%";
const range = (a, b) => fmt(a) + " to " + fmt(b);
const tabs = {
  strategy: "Who should see the ad?",
  economics: "Does the campaign pay off?",
  design: "How large should the next test be?",
  audit: "Can we trust the comparison?",
};
let active = "strategy",
  oldMetric = "adjusted";
function show(id) {
  if (active === "strategy") oldMetric = $("metric").value;
  active = id;
  if (active === "economics" && $("metric").value === "visits")
    $("metric").value = "adjusted";
  if (active === "strategy") $("metric").value = oldMetric;
  $("metric").options[2].disabled = active === "economics";
  $("controls").hidden = ["audit", "design"].includes(active);
  $("headline").textContent = tabs[id];
  for (const tab of Object.keys(tabs)) {
    $(tab).hidden = tab !== id;
    $(tab + "Btn").setAttribute("aria-pressed", String(tab === id));
  }
  render();
}
for (const id of Object.keys(tabs)) $(id + "Btn").onclick = () => show(id);
function row(key, reach = +$("reach").value) {
  return data.policies.find(
    (r) =>
      r.reach === reach && r.policy === key && r.metric === $("metric").value,
  );
}
function plot(reach) {
  const points = [0, ...Array.from({ length: 20 }, (_, i) => (i + 1) * 5)];
  const value = (key, r, field = "estimate") => (r ? row(key, r)[field] : 0);
  const series = policies.map((k) => points.map((r) => value(k, r)));
  const hi = Math.max(
    ...series.flat(),
    ...points.map((r) => value("response", r, "estimate_high")),
  );
  const step = [10, 15, 20, 25, 30, 40, 50, 100, 200, 250, 300, 400].find(
    (s) => s * 5 >= hi,
  );
  const x = (r) => 54 + r * 5.32,
    y = (v) => 245 - (210 * v) / (5 * step);
  const path = (a) => a.map((v, i) => [x(points[i]), y(v)].join(","));
  const unit = $("metric").value === "visits" ? "visits" : "conversions";
  $("chartName").textContent = "Incremental " + unit;
  let svg =
    '<svg viewBox="0 0 615 297" role="img" aria-label="Estimated incremental ' +
    unit +
    ' per 100,000 eligible users by targeting rule and reach" font-size="13" fill="#536783">';
  for (let i = 0; i <= 5; i++) {
    svg +=
      '<path stroke="#dfe5ef" d="M54 ' +
      y(step * i) +
      'H586"/><text text-anchor="end" x="44" y="' +
      (y(step * i) + 4) +
      '">' +
      num(step * i) +
      "</text>";
    svg +=
      '<text text-anchor="middle" x="' +
      x(i * 20) +
      '" y="266">' +
      i * 20 +
      "%</text>";
  }
  svg += '<text x="320" y="293" text-anchor="middle">Audience reach</text>';
  const bounds = ["estimate_high", "estimate_low"].map((field) =>
    path(points.map((r) => value("response", r, field))),
  );
  svg +=
    '<polygon fill="#345ce4" opacity=".10" points="' +
    bounds[0].concat(bounds[1].reverse()).join(" ") +
    '"/>';
  svg +=
    '<path stroke="#526987" stroke-dasharray="3 4" d="M' +
    x(reach) +
    ' 25V245"/><rect x="' +
    (x(reach) - 23) +
    '" width="46" height="22" rx="4" fill="#15233f"/><text x="' +
    x(reach) +
    '" y="16" fill="white" text-anchor="middle">' +
    reach +
    "%</text>";
  for (const i of [2, 1, 0]) {
    const key = policies[i];
    svg +=
      '<polyline stroke="' +
      colors[key] +
      '" stroke-width="' +
      (i === 2 ? 2 : 3) +
      '" stroke-dasharray="' +
      (i === 2 ? "6 5" : "none") +
      '" points="' +
      path(series[i]).join(" ") +
      '" fill="none"/>';
    svg +=
      '<circle cx="' +
      x(reach) +
      '" cy="' +
      y(value(key, reach)) +
      '" r="5.8" stroke="white" stroke-width="2" fill="' +
      colors[key] +
      '"/>';
  }
  for (const r of points.slice(1)) {
    svg +=
      '<rect x="' +
      (x(r) - 13.3) +
      '" width="26.6" height="270" fill="transparent" data-reach="' +
      r +
      '"><title>' +
      r +
      "% · " +
      policies.map((k) => names[k] + " " + fmt(value(k, r))).join(" / ") +
      "</title></rect>";
  }
  $("curve").innerHTML = svg + "</svg>";
  $("comparison").textContent = "At " + reach + "% reach";
  const max = Math.max(...policies.map((k) => row(k).estimate));
  $("bars").innerHTML = policies
    .map((k) => {
      const r = row(k);
      return (
        '<div class="policy"><div class="row"><b>' +
        names[k] +
        '</b><strong style="color:' +
        colors[k] +
        '">' +
        fmt(r.estimate) +
        "</strong><small>" +
        range(r.estimate_low, r.estimate_high) +
        '</small></div><div class="track"><i style="background:' +
        colors[k] +
        ";width:" +
        (100 * r.estimate) / max +
        '%"></i></div></div>'
      );
    })
    .join("");
  const u = row("uplift"),
    diff = -u.vs_response;
  const clear = u.vs_response_high < 0 || u.vs_response_low > 0;
  const headline =
    reach === 100
      ? "All rules select the full audience."
      : clear
        ? (diff > 0 ? "Response" : "Uplift") +
          " leads by " +
          fmt(Math.abs(diff)) +
          " " +
          unit +
          "."
        : "No clear lead between the two models.";
  const note =
    reach === 100
      ? "Reduce reach to compare how the models prioritize customers."
      : "Response minus uplift, per 100,000 eligible users. The paired 95% interval is " +
        range(-u.vs_response_high, -u.vs_response_low) +
        ".";
  $("finding").innerHTML = "<strong>" + headline + "</strong>" + note;
}
$("curve").onclick = (e) => {
  if (e.target.dataset.reach) {
    $("reach").value = e.target.dataset.reach;
    render();
  }
};
function economics(reach) {
  const margin = +$("margin").value,
    cost = +$("cost").value;
  $("marginOut").textContent = money(margin);
  $("costOut").textContent = money(cost);
  $("money").innerHTML = policies
    .map((k) => {
      const r = row(k),
        net = (v) => money(v * margin - cost * reach);
      return (
        '<div class="policy"><div class="row"><b>' +
        names[k] +
        "</b><strong>" +
        net(r.estimate) +
        "</strong></div><small>95% interval: " +
        net(r.estimate_low) +
        " to " +
        net(r.estimate_high) +
        "</small></div>"
      );
    })
    .join("");
  const depths = [5, 10, 20, 40, 60, 100];
  let table =
    "<table><tr><th>Cost</th>" +
    depths.map((d) => "<th>" + d + "%</th>").join("") +
    "</tr>";
  for (const c of [20, 50, 100, 150, 200, 250]) {
    table +=
      "<tr><th>" +
      money(c) +
      "</th>" +
      depths
        .map((d) => {
          const value = margin * row("response", d).estimate - d * c;
          return (
            '<td><button data-cost="' +
            c +
            '" data-depth="' +
            d +
            '" aria-label="' +
            d +
            "% reach at " +
            money(c) +
            ' cost" aria-pressed="' +
            (d === reach && c === cost) +
            '" style="background:' +
            (value < 0 ? "#ffdfc4" : "#dce6ff") +
            '">' +
            money(value) +
            "</button></td>"
          );
        })
        .join("") +
      "</tr>";
  }
  $("heat").innerHTML = table + "</table>";
  $("breakEven").innerHTML =
    "<b>Response targeting breaks even at " +
    money((row("response").estimate * margin) / reach) +
    " per 1,000 selected users.</b> The selected cost is " +
    money(cost) +
    ". These are scenario assumptions, not observed Criteo costs or revenue.";
}
$("heat").onclick = (e) => {
  if (e.target.dataset.cost) {
    $("cost").value = e.target.dataset.cost;
    $("reach").value = e.target.dataset.depth;
    render();
  }
};
function audit() {
  const total = (k) => data.experiment.reduce((s, r) => s + r[k], 0);
  const hold = data.experiment.filter((r) => r.split === "test");
  const n = hold.reduce((s, r) => s + r.users, 0);
  $("stats").innerHTML = [
    ["Source rows", num(total("users"))],
    ["Training rows", num(total("users") - n)],
    ["Unseen test rows", num(n)],
    ["Test conversions", num(hold.reduce((s, r) => s + r.conversions, 0))],
  ]
    .map(([a, b]) => "<div>" + a + "<strong>" + b + "</strong></div>")
    .join("");
  let svg =
    '<svg viewBox="0 0 590 300" role="img" aria-label="Standardized feature differences, centered on zero" font-size="13" fill="#495c78">';
  for (const v of [-0.05, -0.025, 0, 0.025, 0.05]) {
    const x = 300 + 4200 * v;
    svg +=
      '<path stroke="' +
      (v ? "#dce2ef" : "#798ba4") +
      '" d="M' +
      x +
      ' 10V275"/><text x="' +
      x +
      '" y="293" text-anchor="middle">' +
      v +
      "</text>";
  }
  data.balance.forEach((d, i) => {
    const y = 18 + i * 22,
      x = 300 + 4200 * d.smd;
    svg +=
      '<text x="10" y="' +
      (y + 4) +
      '">' +
      d.feature +
      '</text><path stroke="#adc3f7" stroke-width="3" d="M300 ' +
      y +
      "H" +
      x +
      '"/><circle fill="#244bcc" cx="' +
      x +
      '" cy="' +
      y +
      '" r="5"/><text x="580" y="' +
      (y + 4) +
      '" text-anchor="end">' +
      d.smd.toFixed(4) +
      "</text>";
  });
  $("balance").innerHTML = svg + "</svg>";
  $("auditTable").innerHTML =
    "<table><tr><th>Test sample</th><th>Assigned ads</th><th>Control</th></tr>" +
    ["users", "exposed", "visits", "conversions"]
      .map(
        (k) =>
          "<tr><td>" +
          k[0].toUpperCase() +
          k.slice(1) +
          "</td>" +
          [1, 0]
            .map(
              (a) => "<td>" + num(hold.find((r) => r.arm === a)[k]) + "</td>",
            )
            .join("") +
          "</tr>",
      )
      .join("") +
    "<tr><td>Conversion rate</td>" +
    [1, 0]
      .map((a) => {
        const r = hold.find((t) => t.arm === a);
        return "<td>" + pct(r.conversions / r.users) + "</td>";
      })
      .join("") +
    "</tr></table>";
}
function sample(gain) {
  const p = +$("baseline").value / 10000,
    d = gain / 100000,
    q = p + d,
    avg = (p + q) / 2;
  const arm = Math.ceil(
    ((1.959964 * Math.sqrt(2 * avg * (1 - avg)) +
      0.841621 * Math.sqrt(p * (1 - p) + q * (1 - q))) /
      d) **
      2,
  );
  return {
    baseline: p,
    gain_per_100k: gain,
    arm,
    total: 2 * arm,
    daily: +$("volume").value,
    days: Math.ceil((2 * arm) / +$("volume").value),
  };
}
function design() {
  const a = sample(+$("gain").value);
  $("volumeOut").textContent = num(a.daily);
  $("gainOut").textContent = a.gain_per_100k;
  $("baselineOut").textContent = pct(a.baseline);
  $("size").innerHTML =
    "<strong>" +
    num(a.total) +
    " users</strong><p>" +
    num(a.arm) +
    " per arm · " +
    num(a.days) +
    " days of enrollment</p>";
  const gains = [...new Set([5, 10, 20, 40, 80, a.gain_per_100k])].sort(
    (a, b) => a - b,
  );
  $("power").innerHTML = gains
    .map(
      (g) =>
        '<div class="sample"><div class="row"><b>+' +
        g +
        " per 100k</b><span>" +
        num(sample(g).total) +
        '</span></div><div class="track"><i style="width:' +
        (100 * sample(g).total) / sample(5).total +
        "%;background:" +
        (g === a.gain_per_100k ? "#bd4f1c" : "#264ecd") +
        '"></i></div></div>',
    )
    .join("");
}
function render() {
  const reach = +$("reach").value;
  $("reachOut").textContent = reach + "%";
  $("audience").textContent = num(1000 * reach) + " selected";
  if (active === "strategy") plot(reach);
  if (active === "economics") economics(reach);
  if (active === "audit") audit();
  if (active === "design") design();
}
for (const k of [
  "reach",
  "cost",
  "margin",
  "metric",
  "gain",
  "baseline",
  "volume",
])
  $(k).oninput = render;
$("reset").onclick = () => {
  $("gain").value = 20;
  $("baseline").value = 30;
  $("volume").value = 100000;
  $("reach").value = 20;
  $("cost").value = 100;
  $("margin").value = 40;
  $("metric").value = "adjusted";
  oldMetric = "adjusted";
  render();
};
$("export").onclick = () => {
  let rows =
    active === "audit"
      ? data.experiment
      : data.policies.filter((r) => r.metric === $("metric").value);
  if (active === "design") rows = [sample(+$("gain").value)];
  if (active === "economics")
    rows = rows.map((r) => ({
      ...r,
      margin: +$("margin").value,
      cost_per_1000: +$("cost").value,
      net: r.estimate * $("margin").value - r.reach * $("cost").value,
    }));
  const csv = [
    Object.keys(rows[0]).join(","),
    ...rows.map((r) => Object.values(r).join(",")),
  ].join("\n");
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([csv], { type: "text/csv" }));
  a.download = active + ".csv";
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
};
show("strategy");

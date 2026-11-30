/* Interactive part of the crop insurance impact case. Plain JavaScript + Chart.js, from data.json
   (python -m cix.cli all; results/site.json). The power calculator is in core.js, checked against Python in CI. */
(function () {
  'use strict';
  var root = document.getElementById('cix-app');
  if (!root || !window.CIX) return;
  var C = window.CIX;
  var PT = (document.documentElement.lang || '').toLowerCase().indexOf('pt') === 0;
  var LOC = PT ? 'pt-BR' : 'en-US';
  var COL = ['#0f766e', '#b45309', '#6d28d9', '#475569', '#be123c', '#0369a1'];
  var T = PT ? {
    tabs: ['A chegada do seguro', 'Estudo de evento', 'Por que o TWFE engana', 'Seca e resiliência', 'Calculadora de poder'],
    loading: 'Carregando...', year: 'Ano', cov: 'Área segurada com subvenção / área plantada de grãos',
    natT: 'Brasil: parcela da área de soja, milho e trigo coberta por apólices subvencionadas', subT: 'Subvenção federal paga (R$ milhões, nominais)',
    uf: 'Estado', ufT: 'Cobertura no estado contra o Brasil', br: 'Brasil', cohT: 'Municípios da amostra por ano de adoção (cobertura de 5% ou mais)', never: 'Nunca',
    units: 'Municípios', thr: 'Limiar de adoção', thrs: {g: '5% da área', g1: '1% da área', g10: '10% da área'},
    outcome: 'Desfecho', outs: {log_planted: 'Área plantada de grãos', log_value: 'Valor da produção de grãos', soy_yield: 'Produtividade da soja (kg/ha)', log_planted_dt: 'Área plantada, sem a tendência 2000-2005 do município', log_value_dt: 'Valor da produção, sem a tendência 2000-2005', soy_yield_dt: 'Produtividade da soja, sem a tendência 2000-2005'},
    est: 'Estimador', ests: {cs_notyet: 'Callaway-Sant\'Anna, controle ainda não tratado', cs_never: 'Callaway-Sant\'Anna, controle nunca tratado', sa: 'Sun-Abraham'},
    e: 'Anos desde a adoção', eff: 'Efeito', effPct: 'Efeito (%)', band: 'Intervalo de 95%',
    cards: ['Efeito médio depois da adoção', 'TWFE ingênuo', 'Teste de tendências prévias (p)', 'Municípios'],
    thrNote: 'Com os limiares de 1% e 10% só o estimador principal foi rodado (Callaway-Sant\'Anna, controle ainda não tratado).',
    esNote: 'Antes do ano 0 os coeficientes medem se tratados e controles já se afastavam (deveriam ficar perto de zero). Efeitos em log aparecem em %. Erros-padrão por bootstrap agrupado por município (Callaway-Sant\'Anna) ou agrupados por município (Sun-Abraham).',
    bacT: 'Decomposição de Goodman-Bacon do TWFE', bacH: ['Comparação', 'Peso', 'Estimativa'],
    bacTypes: {'Treated vs Untreated': 'Tratados contra nunca tratados', 'Earlier vs Later Treated': 'Tratados antes contra tratados depois', 'Later vs Earlier Treated': 'Tratados depois contra já tratados (proibida)', 'Treated vs Already Treated': 'Tratados contra já tratados (proibida)', 'Later vs Always Treated': 'Contra sempre tratados (proibida)', 'Earlier vs Later': 'Antes contra depois'},
    honT: 'Sensibilidade a violações de tendência paralela (Rambachan e Roth): efeito médio nos 3 primeiros anos', restr: 'Restrição', restrs: {rm: 'Magnitude relativa (M x maior violação antes)', sd: 'Suavidade (M = 0: a tendência anterior continua em linha reta)'}, mbar: 'M (violação pós como múltiplo da maior pré)', lb: 'Limite inferior', ub: 'Limite superior', orig: 'Intervalo original',
    honNote: 'Magnitude relativa: com M = 0 a tendência paralela vale exatamente; com M = 1 a violação depois da adoção pode ser tão grande quanto a maior vista antes. Suavidade: com M = 0 a diferença de tendência anterior à adoção continua em linha reta; M maior deixa a inclinação mudar. Se o intervalo cruza zero, o efeito não sobrevive àquela violação. Os limites usam o estudo de evento de Sun-Abraham.',
    resT: 'Efeito de uma seca (SPI-6 de fevereiro abaixo de -1) na variação da área plantada na safra seguinte, por cobertura no ano anterior', bin: 'Cobertura no ano anterior',
    resH: ['Termo', 'Estimativa', 'Erro-padrão', 'p'], terms: {'drought': 'Seca', 'cov_lag': 'Cobertura no ano anterior', 'drought:cov_lag': 'Seca x cobertura'},
    nextT: 'Variação da área plantada na safra seguinte (log)', valT: 'Variação do valor da produção no ano (log)',
    indT: 'Indenização por seca por hectare plantado (R$)', dry: 'Ano de seca', wet: 'Outros anos', shareT: 'Municípios em seca por ano (SPI-6 de fevereiro abaixo de -1)',
    pw: {n: 'Unidades (municípios, escolas, clientes)', p: 'Parcela tratada', m: 'Períodos antes', r: 'Períodos depois', rho: 'Correlação entre períodos', sigma: 'Desvio-padrão do desfecho', alpha: 'Significância', power: 'Poder desejado'},
    pwC: ['Efeito mínimo detectável', 'Erro-padrão do estimador', 'Em desvios-padrão'], pwT: 'Poder por tamanho do efeito', pwAx: 'Efeito', pwY: 'Poder',
    pwNote: 'Diferenças em diferenças com m períodos antes e r depois e correlação igual entre períodos (McKenzie, 2012). Serve para desenhar uma avaliação: quantas unidades e quantos períodos são precisos para detectar o efeito que importa.'
  } : {
    tabs: ['Insurance arrives', 'Event study', 'Why TWFE misleads', 'Drought and resilience', 'Power calculator'],
    loading: 'Loading...', year: 'Year', cov: 'Area under subsidised policies / grain area planted',
    natT: 'Brazil: share of soybean, corn and wheat area under subsidised policies', subT: 'Federal premium subsidy paid (R$ million, nominal)',
    uf: 'State', ufT: 'Coverage in the state against Brazil', br: 'Brazil', cohT: 'Sample municipalities by year of adoption (coverage of 5% or more)', never: 'Never',
    units: 'Municipalities', thr: 'Adoption threshold', thrs: {g: '5% of area', g1: '1% of area', g10: '10% of area'},
    outcome: 'Outcome', outs: {log_planted: 'Grain area planted', log_value: 'Value of grain output', soy_yield: 'Soybean yield (kg/ha)', log_planted_dt: 'Grain area, net of the municipality\'s 2000-2005 trend', log_value_dt: 'Value of output, net of the 2000-2005 trend', soy_yield_dt: 'Soybean yield, net of the 2000-2005 trend'},
    est: 'Estimator', ests: {cs_notyet: 'Callaway-Sant\'Anna, not-yet-treated controls', cs_never: 'Callaway-Sant\'Anna, never-treated controls', sa: 'Sun-Abraham'},
    e: 'Years since adoption', eff: 'Effect', effPct: 'Effect (%)', band: '95% interval',
    cards: ['Average effect after adoption', 'Naive TWFE', 'Pre-trend test (p)', 'Municipalities'],
    thrNote: 'At the 1% and 10% thresholds only the main estimator was run (Callaway-Sant\'Anna, not-yet-treated controls).',
    esNote: 'Before year 0 the coefficients show whether treated and controls were already drifting apart (they should sit near zero). Log outcomes are shown in %. Standard errors by bootstrap clustered by municipality (Callaway-Sant\'Anna) or clustered by municipality (Sun-Abraham).',
    bacT: 'Goodman-Bacon decomposition of TWFE', bacH: ['Comparison', 'Weight', 'Estimate'],
    bacTypes: {'Treated vs Untreated': 'Treated vs never treated', 'Earlier vs Later Treated': 'Earlier vs later treated', 'Later vs Earlier Treated': 'Later vs already treated (forbidden)', 'Treated vs Already Treated': 'Treated vs already treated (forbidden)', 'Later vs Always Treated': 'Against always treated (forbidden)', 'Earlier vs Later': 'Earlier vs later'},
    honT: 'Sensitivity to violations of parallel trends (Rambachan and Roth): average effect over the first 3 years', restr: 'Restriction', restrs: {rm: 'Relative magnitude (M x largest violation before)', sd: 'Smoothness (M = 0: the earlier trend carries on in a straight line)'}, mbar: 'M (post violation as a multiple of the largest pre)', lb: 'Lower bound', ub: 'Upper bound', orig: 'Original interval',
    honNote: 'Relative magnitude: with M = 0 parallel trends hold exactly; with M = 1 the violation after adoption may be as large as the largest seen before. Smoothness: with M = 0 the trend gap before adoption carries on in a straight line; a larger M lets its slope change. Where the interval crosses zero, the effect does not survive that violation. The bounds use the Sun-Abraham event study.',
    resT: 'Effect of a drought (February SPI-6 below -1) on the change in area planted next season, by coverage the year before', bin: 'Coverage the year before',
    resH: ['Term', 'Estimate', 'Std. error', 'p'], terms: {'drought': 'Drought', 'cov_lag': 'Coverage the year before', 'drought:cov_lag': 'Drought x coverage'},
    nextT: 'Change in area planted next season (log)', valT: 'Change in value of output in the year (log)',
    indT: 'Drought indemnity per hectare planted (R$)', dry: 'Drought year', wet: 'Other years', shareT: 'Municipalities in drought by year (February SPI-6 below -1)',
    pw: {n: 'Units (municipalities, schools, clients)', p: 'Share treated', m: 'Periods before', r: 'Periods after', rho: 'Correlation between periods', sigma: 'Standard deviation of the outcome', alpha: 'Significance', power: 'Power wanted'},
    pwC: ['Minimum detectable effect', 'Standard error of the estimator', 'In standard deviations'], pwT: 'Power by size of effect', pwAx: 'Effect', pwY: 'Power',
    pwNote: 'Difference in differences with m periods before and r after and equal correlation between periods (McKenzie, 2012). It is for designing an evaluation: how many units and periods are needed to detect the effect that matters.'
  };

  var NF = {};
  function fmt(x, d) {
    if (x == null || isNaN(x)) return 'n/a';
    d = d == null ? 0 : d;
    if (!NF[d]) NF[d] = new Intl.NumberFormat(LOC, {minimumFractionDigits: d, maximumFractionDigits: d});
    return NF[d].format(Number(x));
  }
  function pct(x, d) { return x == null || isNaN(x) ? 'n/a' : fmt(100 * x, d == null ? 1 : d) + '%'; }
  function $(id) { return document.getElementById(id); }
  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return {'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]; }); }
  function sel(id, label, opts, val) {
    return '<label class="cix-ctl"><span>' + label + '</span><select id="' + id + '">' + opts.map(function (o) {
      return '<option value="' + esc(o[0]) + '"' + (String(o[0]) === String(val) ? ' selected' : '') + '>' + esc(o[1]) + '</option>'; }).join('') + '</select></label>';
  }
  function num(id, label, val, step, min, max) {
    return '<label class="cix-ctl"><span>' + label + '</span><input type="number" id="' + id + '" value="' + val + '" step="' + step + '" min="' + min + '" max="' + max + '"></label>';
  }
  function card(l, v, s) { return '<div class="cix-card"><div class="cix-card-l">' + l + '</div><div class="cix-card-v">' + v + '</div>' + (s ? '<div class="cix-card-s">' + s + '</div>' : '') + '</div>'; }
  function canvas(id) { return '<div class="cix-chart"><canvas id="' + id + '"></canvas></div>'; }
  function table(h, rows) {
    return '<table class="cix-table"><thead><tr>' + h.map(function (x) { return '<th>' + x + '</th>'; }).join('') + '</tr></thead><tbody>' +
      rows.map(function (r) { return '<tr>' + r.map(function (x) { return '<td>' + x + '</td>'; }).join('') + '</tr>'; }).join('') + '</tbody></table>';
  }
  var charts = {};
  function chart(id, cfg) {
    if (charts[id]) charts[id].destroy();
    var el = $(id); if (!el) return;
    cfg.options = cfg.options || {};
    cfg.options.responsive = true; cfg.options.maintainAspectRatio = false; cfg.options.animation = false;
    charts[id] = new window.Chart(el, cfg);
  }
  function axis(title, extra) { var a = {title: {display: !!title, text: title}}; for (var k in extra || {}) a[k] = extra[k]; return a; }
  function isLog(o) { return o.indexOf('log_') === 0; }
  function show(o, b) { return isLog(o) ? 100 * (Math.exp(b) - 1) : b; }
  function showTxt(o, b, d) { return b == null ? 'n/a' : (isLog(o) ? fmt(show(o, b), d == null ? 1 : d) + '%' : fmt(b, d == null ? 0 : d)); }

  var D, tab = 0;

  function tab1() {
    var ufs = Object.keys(D.by_uf).sort();
    root.querySelector('.cix-body').innerHTML = '<h4>' + T.natT + '</h4>' + canvas('a-nat') + '<h4>' + T.subT + '</h4>' + canvas('a-sub') +
      '<div class="cix-ctls">' + sel('a-uf', T.uf, ufs.map(function (u) { return [u, u]; }), ufs.indexOf('PR') >= 0 ? 'PR' : ufs[0]) +
      sel('a-th', T.thr, [['g', T.thrs.g], ['g1', T.thrs.g1], ['g10', T.thrs.g10]], 'g') + '</div><h4>' + T.ufT + '</h4>' + canvas('a-uf-c') +
      '<h4>' + T.cohT + '</h4>' + canvas('a-coh');
    var N = D.national.filter(function (r) { return r.year >= 2006; });
    chart('a-nat', {type: 'line', data: {labels: N.map(function (r) { return r.year; }), datasets: [
      {label: T.br, data: N.map(function (r) { return 100 * r.coverage; }), borderColor: COL[0], borderWidth: 2, pointRadius: 2}]},
      options: {plugins: {legend: {display: false}}, scales: {x: axis(T.year), y: axis(T.cov + ' (%)', {min: 0})}}});
    chart('a-sub', {type: 'bar', data: {labels: N.map(function (r) { return r.year; }), datasets: [
      {label: T.subT, data: N.map(function (r) { return r.subsidy / 1e6; }), backgroundColor: COL[1]}]},
      options: {plugins: {legend: {display: false}}, scales: {x: axis(T.year), y: axis('R$ mi', {min: 0})}}});
    function draw() {
      var u = $('a-uf').value, yrs = D.meta.years_uf, nat = {};
      D.national.forEach(function (r) { nat[r.year] = r.coverage; });
      chart('a-uf-c', {type: 'line', data: {labels: yrs, datasets: [
        {label: u, data: D.by_uf[u].map(function (v) { return 100 * v; }), borderColor: COL[0], borderWidth: 2, pointRadius: 2},
        {label: T.br, data: yrs.map(function (y) { return 100 * (nat[y] || 0); }), borderColor: COL[3], borderDash: [5, 3], borderWidth: 1.5, pointRadius: 0}]},
        options: {scales: {x: axis(T.year), y: axis(T.cov + ' (%)', {min: 0})}}});
      var c = D.cohorts[$('a-th').value], keys = Object.keys(c).sort(function (a, b) { return (+a || 9999) - (+b || 9999); });
      chart('a-coh', {type: 'bar', data: {labels: keys.map(function (k) { return k === '0' ? T.never : k; }), datasets: [
        {label: T.units, data: keys.map(function (k) { return c[k]; }), backgroundColor: keys.map(function (k) { return k === '0' ? COL[3] : COL[0]; })}]},
        options: {plugins: {legend: {display: false}}, scales: {y: axis(T.units, {min: 0})}}});
    }
    ['a-uf', 'a-th'].forEach(function (id) { $(id).addEventListener('change', draw); });
    draw();
  }

  function tab2() {
    var outs = Object.keys(T.outs).filter(function (o) { return D.es[o]; });
    root.querySelector('.cix-body').innerHTML = '<div class="cix-ctls">' + sel('e-o', T.outcome, outs.map(function (o) { return [o, T.outs[o]]; }), outs[0]) +
      sel('e-s', T.est, ['cs_notyet', 'cs_never', 'sa'].map(function (s) { return [s, T.ests[s]]; }), 'cs_notyet') +
      sel('e-t', T.thr, [['g', T.thrs.g]].concat(D.sens && D.sens.g1 ? [['g1', T.thrs.g1], ['g10', T.thrs.g10]] : []), 'g') + '</div>' +
      '<div class="cix-cards" id="e-cards"></div>' + canvas('e-c') + '<p class="cix-note">' + T.esNote + ' ' + T.thrNote + '</p>';
    function draw() {
      var o = $('e-o').value, th = $('e-t').value;
      // other thresholds carry only the main estimator (Callaway-Sant'Anna, not-yet-treated controls)
      if (th !== 'g') $('e-s').value = 'cs_notyet';
      $('e-s').disabled = th !== 'g';
      var s = $('e-s').value, R = th === 'g' ? D.es[o] : D.sens[th][o], E = R[s];
      var es = (E.es || []).slice().sort(function (a, b) { return a.e - b.e; });
      var lab = es.map(function (r) { return r.e; });
      chart('e-c', {type: 'line', data: {labels: lab, datasets: [
        {label: T.eff, data: es.map(function (r) { return show(o, r.att); }), borderColor: COL[0], backgroundColor: COL[0], borderWidth: 2, pointRadius: 3},
        {label: T.band, data: es.map(function (r) { return show(o, r.lo); }), borderColor: COL[0] + '44', borderWidth: 1, pointRadius: 0, backgroundColor: COL[0] + '22', fill: '+1'},
        {label: 'hi', data: es.map(function (r) { return show(o, r.hi); }), borderColor: COL[0] + '44', borderWidth: 1, pointRadius: 0},
        {label: '0', data: lab.map(function () { return 0; }), borderColor: COL[3], borderWidth: 1, borderDash: [4, 4], pointRadius: 0}]},
        options: {plugins: {legend: {labels: {filter: function (it) { return it.text !== 'hi' && it.text !== '0'; }}}},
          scales: {x: axis(T.e), y: axis(isLog(o) ? T.effPct : T.eff)}}});
      var ov = E.overall || {};
      $('e-cards').innerHTML = card(T.cards[0], showTxt(o, ov.att), ov.se != null ? '± ' + showTxt(o, 1.96 * ov.se).replace('%', ' p.p.') : '') +
        card(T.cards[1], showTxt(o, R.twfe.att)) + card(T.cards[2], E.pretest_p == null ? 'n/a' : (E.pretest_p < 0.001 ? '< ' + fmt(0.001, 3) : fmt(E.pretest_p, 3))) + card(T.cards[3], fmt(R.n));
    }
    ['e-o', 'e-s', 'e-t'].forEach(function (id) { $(id).addEventListener('change', draw); });
    draw();
  }

  function tab3() {
    var outs = Object.keys(T.outs).filter(function (o) { return D.es[o]; });
    root.querySelector('.cix-body').innerHTML = '<div class="cix-ctls">' + sel('b-o', T.outcome, outs.map(function (o) { return [o, T.outs[o]]; }), outs[0]) + '</div>' +
      '<div class="cix-cards" id="b-cards"></div><h4>' + T.bacT + '</h4><div id="b-t"></div>' + canvas('b-c') + '<h4>' + T.honT + '</h4><div class="cix-ctls">' + sel('h-r', T.restr, [['rm', T.restrs.rm], ['sd', T.restrs.sd]], 'sd') + '</div>' + canvas('h-c') + '<p class="cix-note">' + T.honNote + '</p>';
    function draw() {
      var o = $('b-o').value, R = D.es[o];
      $('b-cards').innerHTML = card(T.cards[1], showTxt(o, R.twfe.att)) + card(T.ests.cs_notyet, showTxt(o, R.cs_notyet.overall.att)) +
        card(T.ests.sa, showTxt(o, R.sa.overall.att));
      var B = (R.bacon || []).slice().sort(function (a, b) { return b.weight - a.weight; });
      $('b-t').innerHTML = table(T.bacH, B.map(function (b) { return [T.bacTypes[b.type] || b.type, pct(b.weight), showTxt(o, b.estimate, 2)]; }));
      chart('b-c', {type: 'bar', data: {labels: B.map(function (b) { return T.bacTypes[b.type] || b.type; }), datasets: [
        {label: T.bacH[1], data: B.map(function (b) { return 100 * b.weight; }), backgroundColor: B.map(function (b) { return /Already|Later vs Earlier|Always/.test(b.type) ? COL[4] : COL[0]; })}]},
        options: {indexAxis: 'y', plugins: {legend: {display: false}}, scales: {x: axis(T.bacH[1] + ' (%)', {min: 0})}}});
      var sd = $('h-r').value === 'sd', H = R.honest ? (sd ? R.honest.smooth : R.honest.bounds) || [] : [];
      if (!H.length) { if (charts['h-c']) charts['h-c'].destroy(); return; }
      var labs = [T.orig].concat(H.map(function (h) { return 'M = ' + fmt(sd ? h.M : h.Mbar, sd ? 2 : 1); }));
      var lo = [R.honest.original.lb].concat(H.map(function (h) { return h.lb; })), hi = [R.honest.original.ub].concat(H.map(function (h) { return h.ub; }));
      chart('h-c', {type: 'bar', data: {labels: labs, datasets: [
        {label: T.lb + ' / ' + T.ub, data: lo.map(function (l, i) { return [show(o, l), show(o, hi[i])]; }), backgroundColor: labs.map(function (_, i) { return i === 0 ? COL[3] : COL[0]; })}]},
        options: {plugins: {legend: {display: false}}, scales: {y: axis(isLog(o) ? T.effPct : T.eff)}}});
    }
    $('b-o').addEventListener('change', draw);
    $('h-r').addEventListener('change', draw);
    draw();
  }

  function tab4() {
    var R = D.resilience;
    root.querySelector('.cix-body').innerHTML = '<h4>' + T.resT + '</h4>' + canvas('r-bins') + '<h4>' + T.nextT + '</h4><div id="r-t1"></div><h4>' + T.valT +
      '</h4><div id="r-t2"></div><h4>' + T.indT + '</h4>' + canvas('r-ind') + '<h4>' + T.shareT + '</h4>' + canvas('r-share');
    var bins = (R.bins || []).filter(function (b) { return /cov_bin/.test(b.term); });
    chart('r-bins', {type: 'bar', data: {labels: bins.map(function (b) { return b.term.replace(/^cov_bin::/, '').replace(/:drought$/, ''); }), datasets: [
      {label: T.effPct, data: bins.map(function (b) { return 100 * (Math.exp(b.est) - 1); }), backgroundColor: COL[0]}]},
      options: {plugins: {legend: {display: false}}, scales: {x: axis(T.bin), y: axis(T.effPct)}}});
    function tt(rows) { return table(T.resH, rows.map(function (r) { return [T.terms[r.term] || r.term, fmt(r.est, 4), fmt(r.se, 4), fmt(r.p, 3)]; })); }
    $('r-t1').innerHTML = tt(R.next_area || []); $('r-t2').innerHTML = tt(R.value || []);
    var I = R.indemnity || [], lab = []; I.forEach(function (r) { if (lab.indexOf(r.cov_bin) < 0) lab.push(r.cov_bin); });
    chart('r-ind', {type: 'bar', data: {labels: lab, datasets: [1, 0].map(function (dr, i) {
      return {label: dr ? T.dry : T.wet, data: lab.map(function (b) { var x = I.filter(function (r) { return r.cov_bin === b && r.drought === dr; })[0]; return x ? x.indemnity_per_ha : null; }), backgroundColor: [COL[1], COL[3]][i]}; })},
      options: {scales: {x: axis(T.bin), y: axis('R$/ha', {min: 0})}}});
    var S = (R.drought_share_by_year || []).filter(function (r) { return r.year >= 2000; });
    chart('r-share', {type: 'bar', data: {labels: S.map(function (r) { return r.year; }), datasets: [
      {label: T.shareT, data: S.map(function (r) { return 100 * r.share_drought; }), backgroundColor: COL[4]}]},
      options: {plugins: {legend: {display: false}}, scales: {x: axis(T.year), y: axis('%', {min: 0})}}});
  }

  function tab5() {
    root.querySelector('.cix-body').innerHTML = '<div class="cix-ctls">' + num('p-n', T.pw.n, 600, 10, 10, 1000000) + num('p-p', T.pw.p, 0.5, 0.05, 0.05, 0.95) +
      num('p-m', T.pw.m, 3, 1, 1, 50) + num('p-r', T.pw.r, 3, 1, 1, 50) + num('p-rho', T.pw.rho, 0.6, 0.05, 0, 0.99) + num('p-s', T.pw.sigma, 1, 0.1, 0.01, 1e9) +
      num('p-a', T.pw.alpha, 0.05, 0.01, 0.001, 0.2) + num('p-w', T.pw.power, 0.8, 0.05, 0.5, 0.99) + '</div><div class="cix-cards" id="p-cards"></div>' +
      '<h4>' + T.pwT + '</h4>' + canvas('p-c') + '<p class="cix-note">' + T.pwNote + '</p>';
    function v(id) { return parseFloat($(id).value); }
    function draw() {
      var n = v('p-n'), p = v('p-p'), m = Math.max(1, Math.round(v('p-m'))), r = Math.max(1, Math.round(v('p-r'))), rho = v('p-rho'), s = v('p-s'), a = v('p-a'), w = v('p-w');
      if ([n, p, rho, s, a, w].some(isNaN) || p <= 0 || p >= 1 || n <= 1) return;
      var se = C.se(n, p, m, r, rho, s), md = C.mde(n, p, m, r, rho, s, a, w);
      $('p-cards').innerHTML = card(T.pwC[0], fmt(md, 3)) + card(T.pwC[1], fmt(se, 3)) + card(T.pwC[2], fmt(md / s, 3));
      var xs = []; for (var i = 0; i <= 40; i++) xs.push(md * 2 * i / 40);
      chart('p-c', {type: 'line', data: {labels: xs.map(function (x) { return fmt(x, 3); }), datasets: [
        {label: T.pwY, data: xs.map(function (x) { return 100 * C.power(x, n, p, m, r, rho, s, a); }), borderColor: COL[0], borderWidth: 2, pointRadius: 0}]},
        options: {plugins: {legend: {display: false}}, scales: {x: axis(T.pwAx, {ticks: {maxTicksLimit: 8}}), y: axis(T.pwY + ' (%)', {min: 0, max: 100})}}});
    }
    root.querySelectorAll('.cix-body input').forEach(function (el) { el.addEventListener('input', draw); });
    draw();
  }

  var TABS = [tab1, tab2, tab3, tab4, tab5];
  function build() {
    root.innerHTML = '<div class="cix-tabs">' + T.tabs.map(function (t, i) { return '<button data-i="' + i + '"' + (i === tab ? ' class="on"' : '') + '>' + t + '</button>'; }).join('') +
      '</div><div class="cix-body"></div>';
    root.querySelectorAll('.cix-tabs button').forEach(function (b) {
      b.addEventListener('click', function () {
        tab = +b.getAttribute('data-i');
        root.querySelectorAll('.cix-tabs button').forEach(function (x) { x.classList.toggle('on', x === b); });
        Object.keys(charts).forEach(function (k) { charts[k].destroy(); delete charts[k]; });
        TABS[tab]();
      });
    });
    TABS[tab]();
  }
  root.innerHTML = '<p class="cix-note">' + T.loading + '</p>';
  var started = false;
  function start() {
    if (started) return; started = true;
    fetch(root.getAttribute('data-src')).then(function (r) { return r.json(); }).then(function (d) { D = d; build(); });
  }
  if ('IntersectionObserver' in window) {
    var io = new IntersectionObserver(function (es) { if (es.some(function (e) { return e.isIntersecting; })) { io.disconnect(); start(); } }, {rootMargin: '800px 0px'});
    io.observe(root);
  }
  if (document.readyState === 'complete') setTimeout(start, 3000);
  else window.addEventListener('load', function () { setTimeout(start, 3000); });
})();

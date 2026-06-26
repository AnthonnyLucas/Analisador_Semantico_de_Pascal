/* ═══════════════════════════════════════════════════════════════
   PASCAL ANALYZER — APP.JS
   Conecta ao servidor local (server.py) via fetch(),
   busca a lista de arquivos .pas e envia para análise.
════════════════════════════════════════════════════════════════ */

'use strict';

const API = 'http://localhost:8765';

// ── Estado global ─────────────────────────────────────────────
const state = {
  data:          null,
  activeTab:     'lexical',
  tokenFilter:   null,
  astZoom:       null,
  astSvgGroup:   null,
};

// ── Categorias de tokens ──────────────────────────────────────
const TOKEN_CATEGORIES = {
  PROGRAM:'keyword',VAR:'keyword',BEGIN:'keyword',END:'keyword',
  IF:'keyword',THEN:'keyword',ELSE:'keyword',WHILE:'keyword',
  DO:'keyword',FOR:'keyword',TO:'keyword',AND:'keyword',
  OR:'keyword',NOT:'keyword',DIV:'keyword',MOD:'keyword',
  TRUE:'keyword',FALSE:'keyword',
  WRITELN:'keyword',WRITE:'keyword',READLN:'keyword',READ:'keyword',
  INTEGER:'type',REAL:'type',STRING:'type',BOOLEAN:'type',
  ID:'identifier',
  INT_NUM:'number',REAL_NUM:'number',
  STRING_LIT:'string',
  PLUS:'operator',MINUS:'operator',MULTIPLY:'operator',
  DIVIDE:'operator',EQ:'operator',NEQ:'operator',
  LT:'operator',GT:'operator',LTE:'operator',GTE:'operator',
  ASSIGN:'operator',
  SEMICOLON:'punctuation',COLON:'punctuation',COMMA:'punctuation',
  DOT:'punctuation',LPAREN:'punctuation',RPAREN:'punctuation',
};

const CATEGORY_LABELS = {
  keyword:'Palavra-chave', type:'Tipo', identifier:'Identificador',
  number:'Número', string:'String', operator:'Operador', punctuation:'Pontuação',
};

// ── Cores dos nós da AST ──────────────────────────────────────
const AST_NODE_COLORS = {
  ProgramNode:'#58A6FF', VarDeclNode:'#3FB950', AssignNode:'#79C0FF',
  IfNode:'#D29922',      WhileNode:'#D29922',   ForNode:'#D29922',
  WriteNode:'#BC8CFF',   ReadNode:'#BC8CFF',
  BinOpNode:'#FFA657',   UnaryOpNode:'#FFA657',
  NumberNode:'#7EE787',  StringNode:'#A5D6FF',  BoolNode:'#7EE787',
  VarNode:'#39C5CF',
};

function escHtml(s) {
  return String(s)
    .replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
}

// ══════════════════════════════════════════════════════════════
// SERVIDOR — checagem e lista de arquivos
// ══════════════════════════════════════════════════════════════
function setServerStatus(state_str, text) {
  const el = document.getElementById('serverStatus');
  el.className = `server-status server-status--${state_str}`;
  el.querySelector('.server-status__text').textContent = text;
}

async function loadFileList() {
  setServerStatus('wait', 'Conectando ao servidor…');
  const select = document.getElementById('fileSelect');
  const btn    = document.getElementById('analyzeBtn');

  try {
    const res   = await fetch(`${API}/files`);
    const data  = await res.json();
    const files = data.files || [];

    if (!files.length) {
      select.innerHTML = '<option value="">Nenhum arquivo .pas encontrado</option>';
      setServerStatus('err', 'Nenhum arquivo encontrado');
      return;
    }

    select.innerHTML =
      '<option value="">— selecione um arquivo —</option>' +
      files.map(f => `<option value="${escHtml(f)}">${escHtml(f)}</option>`).join('');

    btn.disabled = false;
    setServerStatus('ok', `Servidor OK — ${files.length} arquivo(s) disponível(is)`);
  } catch (e) {
    select.innerHTML = '<option value="">Servidor não encontrado</option>';
    setServerStatus('err', 'Servidor offline — rode: python main.py --serve');
    btn.disabled = true;
  }
}

// ══════════════════════════════════════════════════════════════
// ANÁLISE — chama a API
// ══════════════════════════════════════════════════════════════
async function analyze() {
  const file = document.getElementById('fileSelect').value;
  if (!file) { alert('Selecione um arquivo .pas antes de analisar.'); return; }

  setStatus('loading', `Analisando ${file}…`);
  document.getElementById('analyzeBtn').disabled = true;

  try {
    const res  = await fetch(`${API}/analyze`, {
      method:  'POST',
      headers: { 'Content-Type': 'application/json' },
      body:    JSON.stringify({ file }),
    });
    const data = await res.json();

    if (data.error && !data.source_code) {
      setStatus('error', data.error);
      alert(`Erro: ${data.error}`);
      return;
    }

    renderAll(data);
  } catch (e) {
    setStatus('error', 'Falha na comunicação com o servidor');
    alert('Não foi possível comunicar com o servidor.\nVerifique se ele está rodando.');
  } finally {
    document.getElementById('analyzeBtn').disabled = false;
  }
}

// ══════════════════════════════════════════════════════════════
// RENDERIZAÇÃO GERAL
// ══════════════════════════════════════════════════════════════
function renderAll(data) {
  state.data        = data;
  state.tokenFilter = null;

  document.getElementById('sourceFileName').textContent =
    data.source_file || '—';

  if (data.source_code) {
    const errorLines = extractErrorLines(data.phases?.semantic?.errors || []);
    renderSourceCode(data.source_code, errorLines);
  }

  const phases = data.phases || {};
  if (phases.lexical)   renderLexical(phases.lexical);
  if (phases.syntactic) { renderSyntactic(phases.syntactic); setupReplayBtn(phases.syntactic); }
  if (phases.semantic)  renderSemantic(phases.semantic);

  const semOk = phases.semantic?.success !== false;
  const synOk = phases.syntactic?.success !== false;
  const lexOk = phases.lexical?.success   !== false;

  if (lexOk && synOk && semOk) {
    setStatus('success', 'Análise concluída — sem erros');
  } else {
    const n = (phases.semantic?.errors || []).length;
    setStatus('error', `${n} erro(s) encontrado(s)`);
  }
}

function extractErrorLines(errors) {
  return errors
    .map(m => { const r = m.match(/[Ll]inha\s+(\d+)/); return r ? +r[1] : null; })
    .filter(Boolean);
}

// ══════════════════════════════════════════════════════════════
// CÓDIGO-FONTE com syntax highlight
// ══════════════════════════════════════════════════════════════
const PASCAL_KEYWORDS = new Set([
  'program','var','begin','end','if','then','else','while','do',
  'for','to','writeln','write','readln','read','true','false',
  'div','mod','and','or','not',
]);
const PASCAL_TYPES = new Set(['integer','real','string','boolean']);

function highlightPascal(line) {
  if (/^\s*\{/.test(line))
    return `<span class="sh-comment">${escHtml(line)}</span>`;

  let out = '', i = 0;
  while (i < line.length) {
    if (line[i] === '{') {
      const e = line.indexOf('}', i);
      const c = e === -1 ? line.slice(i) : line.slice(i, e + 1);
      out += `<span class="sh-comment">${escHtml(c)}</span>`;
      i += c.length; continue;
    }
    if (line[i] === "'") {
      let j = i + 1;
      while (j < line.length && line[j] !== "'") j++;
      out += `<span class="sh-string">${escHtml(line.slice(i, j + 1))}</span>`;
      i = j + 1; continue;
    }
    if (/\d/.test(line[i])) {
      let j = i;
      while (j < line.length && /[\d.]/.test(line[j])) j++;
      out += `<span class="sh-number">${escHtml(line.slice(i, j))}</span>`;
      i = j; continue;
    }
    if (/[a-zA-Z_]/.test(line[i])) {
      let j = i;
      while (j < line.length && /[a-zA-Z0-9_]/.test(line[j])) j++;
      const word = line.slice(i, j), low = word.toLowerCase();
      if (PASCAL_KEYWORDS.has(low))
        out += `<span class="sh-keyword">${escHtml(word)}</span>`;
      else if (PASCAL_TYPES.has(low))
        out += `<span class="sh-type">${escHtml(word)}</span>`;
      else
        out += `<span class="sh-identifier">${escHtml(word)}</span>`;
      i = j; continue;
    }
    out += escHtml(line[i]); i++;
  }
  return out;
}

function renderSourceCode(src, errorLines = []) {
  const container = document.getElementById('sourceView');
  const errSet    = new Set(errorLines);
  container.innerHTML = src.split('\n').map((line, i) => {
    const n   = i + 1;
    const cls = errSet.has(n) ? 'source-line--highlighted' : '';
    return `<div class="source-line ${cls}" data-line="${n}">
      <span class="source-line__num">${n}</span>
      <span class="source-line__code">${highlightPascal(line)}</span>
    </div>`;
  }).join('');
}

// ══════════════════════════════════════════════════════════════
// FASE 1 — LÉXICA
// ══════════════════════════════════════════════════════════════
function renderLexical(phase) {
  const tokens  = phase.tokens || [];
  const pill    = document.getElementById('lexPill');
  const info    = document.getElementById('lexInfo');
  const body    = document.getElementById('tokenTableBody');
  const empty   = document.getElementById('lexEmpty');
  const filters = document.getElementById('tokenFilters');

  pill.textContent = tokens.length;
  pill.className   = `phase-tab__pill ${phase.success ? 'phase-tab__pill--ok' : 'phase-tab__pill--error'}`;
  info.textContent = `${tokens.length} tokens gerados`;

  if (!tokens.length) { empty.style.display = 'flex'; return; }
  empty.style.display = 'none';

  const cats = [...new Set(tokens.map(t => TOKEN_CATEGORIES[t.type] || 'punctuation'))];
  filters.innerHTML = cats.map(c =>
    `<button class="filter-chip ${state.tokenFilter === c ? 'filter-chip--active' : ''}" data-cat="${c}">
      ${CATEGORY_LABELS[c] || c}
    </button>`
  ).join('');
  filters.querySelectorAll('.filter-chip').forEach(btn => {
    btn.addEventListener('click', () => {
      state.tokenFilter = state.tokenFilter === btn.dataset.cat ? null : btn.dataset.cat;
      renderLexical(phase);
    });
  });

  const filtered = state.tokenFilter
    ? tokens.filter(t => (TOKEN_CATEGORIES[t.type] || 'punctuation') === state.tokenFilter)
    : tokens;

  body.innerHTML = filtered.map((t, i) => {
    const cat   = TOKEN_CATEGORIES[t.type] || 'punctuation';
    const label = CATEGORY_LABELS[cat]     || cat;
    return `<tr style="animation-delay:${Math.min(i*12,600)}ms">
      <td>${t.line}</td>
      <td><span class="token-badge cat-${cat}">${t.type}</span></td>
      <td class="token-value">${escHtml(t.value)}</td>
      <td>${label}</td>
    </tr>`;
  }).join('');
}

// ══════════════════════════════════════════════════════════════
// FASE 2 — SINTÁTICA (D3 + animação)
// ══════════════════════════════════════════════════════════════
function getNodeLabel(n) {
  switch (n.type) {
    case 'ProgramNode':  return `Program\n${n.name}`;
    case 'VarDeclNode':  return `var\n${(n.variables||[]).join(', ')} : ${n.var_type}`;
    case 'AssignNode':   return `assign\n${n.name} :=`;
    case 'IfNode':       return `if\nlinha ${n.line}`;
    case 'WhileNode':    return `while\nlinha ${n.line}`;
    case 'ForNode':      return `for\n${n.var}`;
    case 'WriteNode':    return `writeln\nlinha ${n.line}`;
    case 'ReadNode':     return `readln\nlinha ${n.line}`;
    case 'BinOpNode':    return `op\n${n.operator}`;
    case 'UnaryOpNode':  return `unary\n${n.operator}`;
    case 'NumberNode':   return `num\n${n.value}`;
    case 'StringNode':   return `str\n'${n.value}'`;
    case 'BoolNode':     return `bool\n${n.value}`;
    case 'VarNode':      return `var\n${n.name}`;
    default:             return n.type || '?';
  }
}

function astToD3(node) {
  if (!node || typeof node !== 'object') return null;
  const d = {
    id: Math.random().toString(36).slice(2),
    type: node.type,
    label: getNodeLabel(node),
    color: AST_NODE_COLORS[node.type] || '#8B949E',
    raw: node,
    children: [],
  };

  const push = (child, lbl) => {
    const c = astToD3(child);
    if (c) { if (lbl) c.contextLabel = lbl; d.children.push(c); }
  };

  switch (node.type) {
    case 'ProgramNode':
      (node.var_section||[]).forEach(x => push(x));
      (node.block||[]).forEach(x => push(x));
      break;
    case 'AssignNode':   push(node.value); break;
    case 'IfNode':
      push(node.condition,'cond');
      (node.then_block||[]).forEach(x => push(x,'then'));
      (node.else_block||[]).forEach(x => push(x,'else'));
      break;
    case 'WhileNode':
      push(node.condition,'cond');
      (node.block||[]).forEach(x => push(x,'do'));
      break;
    case 'ForNode':
      push(node.start,'início'); push(node.end,'fim');
      (node.block||[]).forEach(x => push(x,'do'));
      break;
    case 'BinOpNode':   push(node.left,'esq');  push(node.right,'dir'); break;
    case 'UnaryOpNode': push(node.operand); break;
    case 'WriteNode':
    case 'ReadNode':    (node.args||[]).forEach(x => push(x,'arg')); break;
  }

  if (!d.children.length) delete d.children;
  return d;
}

function renderSyntactic(phase) {
  const pill  = document.getElementById('synPill');
  const info  = document.getElementById('synInfo');
  const empty = document.getElementById('synEmpty');

  pill.textContent = phase.success ? '✓' : '✗';
  pill.className   = `phase-tab__pill ${phase.success ? 'phase-tab__pill--ok' : 'phase-tab__pill--error'}`;

  if (!phase.success || !phase.ast) {
    info.textContent    = phase.error || 'Erro sintático';
    empty.style.display = 'flex';
    return;
  }

  empty.style.display = 'none';
  info.textContent    = 'Árvore Sintática Abstrata — hover nos nós para detalhes';
  drawAST(phase.ast);
}

function drawAST(astData) {
  const container = document.getElementById('astContainer');
  const svg       = d3.select('#astSvg');
  const tooltip   = document.getElementById('astTooltip');
  svg.selectAll('*').remove();

  const W = container.clientWidth;
  const H = container.clientHeight;

  const g = svg.append('g').attr('class','ast-root');
  state.astSvgGroup = g;

  const zoom = d3.zoom().scaleExtent([0.1,3])
    .on('zoom', e => g.attr('transform', e.transform));
  state.astZoom = zoom;
  svg.call(zoom);

  document.getElementById('fitBtn').onclick = () => fitAST(svg, zoom, W, H);

  const root      = d3.hierarchy(astToD3(astData));
  const treeLayout = d3.tree().nodeSize([130,90])
    .separation((a,b) => a.parent===b.parent ? 1.2 : 1.6);
  treeLayout(root);

  const nodes     = root.descendants();
  const links     = root.links();
  const maxDepth  = d3.max(nodes, d => d.depth);
  const linkGroup = g.append('g').attr('class','links');
  const nodeGroup = g.append('g').attr('class','nodes');

  const linkGen = d3.linkVertical().x(d=>d.x).y(d=>d.y);

  function animateDepth(depth) {
    if (depth > maxDepth) { fitAST(svg, zoom, W, H); return; }

    const dLinks = links.filter(l => l.target.depth === depth);
    const dNodes = nodes.filter(n => n.depth === depth);

    dLinks.forEach((link, i) => {
      const path = linkGroup.append('path')
        .datum(link).attr('class','ast-link')
        .attr('d', linkGen)
        .attr('stroke', link.target.data.color || '#30363D')
        .attr('stroke-opacity', 0.35)
        .attr('stroke-dasharray', function() { return this.getTotalLength(); })
        .attr('stroke-dashoffset', function() { return this.getTotalLength(); })
        .style('opacity', 0);

      path.transition().delay(i*30).duration(350).ease(d3.easeCubicOut)
        .style('opacity',1).attr('stroke-dashoffset',0);

      if (link.target.data.contextLabel) {
        const mx = (link.source.x + link.target.x) / 2;
        const my = (link.source.y + link.target.y) / 2;
        linkGroup.append('text')
          .attr('x',mx).attr('y',my)
          .attr('text-anchor','middle')
          .attr('dominant-baseline','middle')
          .attr('fill','#484F58')
          .attr('font-family','JetBrains Mono, monospace')
          .attr('font-size','9px')
          .style('opacity',0)
          .text(link.target.data.contextLabel)
          .transition().delay(i*30+200).duration(200).style('opacity',1);
      }
    });

    dNodes.forEach((d, i) => {
      const grp = nodeGroup.append('g')
        .attr('class','ast-node')
        .attr('transform',`translate(${d.x},${d.y})`)
        .style('cursor','pointer');

      grp.append('circle').attr('r',0)
        .attr('fill', d.data.color || '#58A6FF')
        .attr('fill-opacity', 0.18)
        .attr('stroke', d.data.color || '#58A6FF')
        .attr('stroke-width', 2)
        .transition().delay(i*40+80).duration(400)
        .ease(d3.easeElasticOut.amplitude(1).period(0.4))
        .attr('r', 8);

      const lines = (d.data.label||'').split('\n');
      lines.forEach((ln, li) => {
        grp.append('text')
          .attr('x',0).attr('y', 8 + 14 + li*13)
          .attr('text-anchor','middle')
          .attr('class', li===0 ? 'node-label-main' : '')
          .attr('fill',  li===0 ? '#E6EDF3' : '#8B949E')
          .attr('font-family','JetBrains Mono, monospace')
          .attr('font-size', li===0 ? '11px' : '9px')
          .attr('font-weight', li===0 ? '600' : '400')
          .style('opacity',0)
          .text(ln.length>14 ? ln.slice(0,13)+'…' : ln)
          .transition().delay(i*40+200).duration(250).style('opacity',1);
      });

      grp.on('mouseenter', function(event) {
          showTooltip(event, d.data.raw, tooltip);
          d3.select(this).select('circle').transition().duration(150)
            .attr('r',11).attr('fill-opacity',0.35);
        })
        .on('mousemove', event => positionTooltip(event, tooltip))
        .on('mouseleave', function() {
          tooltip.classList.remove('visible');
          d3.select(this).select('circle').transition().duration(150)
            .attr('r',8).attr('fill-opacity',0.18);
        });
    });

    setTimeout(() => animateDepth(depth+1), 220);
  }

  animateDepth(0);
}

function fitAST(svg, zoom, W, H) {
  const g = state.astSvgGroup; if (!g) return;
  const b = g.node().getBBox(); if (!b.width || !b.height) return;
  const s = Math.min(0.9, Math.min(W/(b.width+80), H/(b.height+80)));
  const tx = W/2 - s*(b.x + b.width/2);
  const ty = 40  - s*b.y;
  svg.transition().duration(600).ease(d3.easeCubicInOut)
    .call(zoom.transform, d3.zoomIdentity.translate(tx,ty).scale(s));
}

function setupReplayBtn(phase) {
  document.getElementById('replayBtn').onclick = () => {
    if (phase?.ast) drawAST(phase.ast);
  };
}

function showTooltip(event, raw, el) {
  if (!raw) return;
  const rows = [];
  if (raw.line)                rows.push(['linha',  raw.line]);
  if (raw.name)                rows.push(['nome',   raw.name]);
  if (raw.value !== undefined) rows.push(['valor',  raw.value]);
  if (raw.var_type)            rows.push(['tipo',   raw.var_type]);
  if (raw.operator)            rows.push(['op',     raw.operator]);
  if (raw.variables)           rows.push(['vars',   raw.variables.join(', ')]);

  el.innerHTML = `
    <div class="ast-tooltip__type">${raw.type||'?'}</div>
    ${rows.map(([k,v])=>`
      <div class="ast-tooltip__row">
        <span class="ast-tooltip__key">${k}</span>
        <span class="ast-tooltip__val">${escHtml(v)}</span>
      </div>`).join('')}`;
  el.classList.add('visible');
  positionTooltip(event, el);
}

function positionTooltip(event, el) {
  const r   = document.getElementById('astContainer').getBoundingClientRect();
  const x   = event.clientX - r.left + 14;
  const y   = event.clientY - r.top  - 10;
  el.style.left = `${Math.max(0, Math.min(x, r.width  - el.offsetWidth  - 20))}px`;
  el.style.top  = `${Math.max(0, Math.min(y, r.height - el.offsetHeight - 20))}px`;
}

// ══════════════════════════════════════════════════════════════
// FASE 3 — SEMÂNTICA
// ══════════════════════════════════════════════════════════════
function renderSemantic(phase) {
  const symbols  = phase.symbol_table || [];
  const errors   = phase.errors       || [];
  const warnings = phase.warnings     || [];
  const total    = errors.length + warnings.length;

  const pill = document.getElementById('semPill');
  pill.textContent = errors.length ? `${errors.length} erros` : '✓';
  pill.className   = `phase-tab__pill ${phase.success ? 'phase-tab__pill--ok' : 'phase-tab__pill--error'}`;

  // Tabela de símbolos
  document.getElementById('symbolCount').textContent = symbols.length;
  const symEmpty = document.getElementById('semSymEmpty');
  const symBody  = document.getElementById('symbolTableBody');

  if (symbols.length) {
    symEmpty.style.display = 'none';
    symBody.innerHTML = symbols.map((s,i) => `
      <tr style="animation-delay:${i*40}ms">
        <td>${escHtml(s.name)}</td>
        <td><span class="type-badge type-${s.type}">${s.type}</span></td>
        <td>${s.line}</td>
        <td class="${s.initialized ? 'init-yes' : 'init-no'}">
          ${s.initialized ? '✓ sim' : '✗ não'}
        </td>
      </tr>`).join('');
  } else {
    symEmpty.style.display = 'flex';
    symBody.innerHTML = '';
  }

  // Diagnósticos
  document.getElementById('diagCount').textContent = total;
  const diagEmpty = document.getElementById('semDiagEmpty');
  const diagList  = document.getElementById('diagnosticsList');

  if (total === 0 && phase.success) {
    diagEmpty.style.display = 'none';
    diagList.innerHTML = `
      <div class="diag-success">
        <span>✓</span>
        <span>Nenhum erro ou aviso semântico encontrado.</span>
      </div>`;
    return;
  }

  diagEmpty.style.display = 'none';
  const items = [
    ...errors.map(msg   => ({ type:'error',   msg })),
    ...warnings.map(msg => ({ type:'warning', msg })),
  ];

  diagList.innerHTML = items.map((item, i) => {
    const ln  = item.msg.match(/[Ll]inha\s+(\d+)/);
    const num = ln ? +ln[1] : null;
    const cls = item.type === 'error' ? 'error' : 'warning';
    const ico = item.type === 'error' ? '✘' : '⚠';
    return `
      <div class="diagnostic-item diagnostic-item--${cls}"
           data-line="${num||''}"
           style="animation-delay:${i*50}ms">
        <span class="diagnostic-icon diagnostic-icon--${cls}">${ico}</span>
        <div class="diagnostic-body">
          <div class="diagnostic-message">${escHtml(item.msg)}</div>
          ${num ? `<div class="diagnostic-meta">Linha ${num} · clique para destacar no código</div>` : ''}
        </div>
      </div>`;
  }).join('');

  diagList.querySelectorAll('.diagnostic-item[data-line]').forEach(el => {
    const line = +el.dataset.line;
    if (!line) return;
    el.addEventListener('click', () => {
      document.querySelectorAll('.source-line--highlighted')
        .forEach(e => e.classList.remove('source-line--highlighted'));
      const target = document.querySelector(`.source-line[data-line="${line}"]`);
      if (target) {
        target.classList.add('source-line--highlighted');
        target.scrollIntoView({ behavior:'smooth', block:'center' });
      }
    });
  });
}

// ══════════════════════════════════════════════════════════════
// STATUS TOPBAR
// ══════════════════════════════════════════════════════════════
function setStatus(s, text) {
  document.querySelector('.status-dot').className  = `status-dot status-dot--${s}`;
  document.querySelector('.status-text').textContent = text;
}

// ══════════════════════════════════════════════════════════════
// NAVEGAÇÃO ENTRE ABAS
// ══════════════════════════════════════════════════════════════
function setupTabs() {
  document.querySelectorAll('.phase-tab').forEach(btn => {
    btn.addEventListener('click', () => {
      state.activeTab = btn.dataset.tab;
      document.querySelectorAll('.phase-tab').forEach(b => b.classList.remove('phase-tab--active'));
      document.querySelectorAll('.tab-panel').forEach(p => p.classList.remove('tab-panel--active'));
      btn.classList.add('phase-tab--active');
      document.getElementById(`tab-${btn.dataset.tab}`).classList.add('tab-panel--active');

      if (btn.dataset.tab === 'syntactic' && state.data?.phases?.syntactic?.ast) {
        setTimeout(() => fitAST(
          d3.select('#astSvg'), state.astZoom,
          document.getElementById('astContainer').clientWidth,
          document.getElementById('astContainer').clientHeight
        ), 50);
      }
    });
  });
}

// ══════════════════════════════════════════════════════════════
// INICIALIZAÇÃO
// ══════════════════════════════════════════════════════════════
document.addEventListener('DOMContentLoaded', () => {
  setupTabs();
  loadFileList();

  document.getElementById('analyzeBtn').addEventListener('click', analyze);
  document.getElementById('reloadFilesBtn').addEventListener('click', loadFileList);

  document.getElementById('clearBtn').addEventListener('click', () => {
    document.getElementById('sourceView').innerHTML = `
      <div class="source-view__empty">
        <div class="source-view__empty-icon">{ }</div>
        <p>Nenhum programa carregado</p>
      </div>`;
    document.getElementById('sourceFileName').textContent  = '—';
    document.getElementById('tokenTableBody').innerHTML    = '';
    document.getElementById('symbolTableBody').innerHTML   = '';
    document.getElementById('diagnosticsList').innerHTML   = '';
    d3.select('#astSvg').selectAll('*').remove();
    setStatus('idle', 'Aguardando análise');
    state.data = null;
  });

  window.addEventListener('resize', () => {
    if (state.activeTab === 'syntactic' && state.data?.phases?.syntactic?.ast) {
      fitAST(
        d3.select('#astSvg'), state.astZoom,
        document.getElementById('astContainer').clientWidth,
        document.getElementById('astContainer').clientHeight
      );
    }
  });
});

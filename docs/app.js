const API = localStorage.getItem('apiBase') || 'http://127.0.0.1:8000';
const state = { token: localStorage.getItem('token') || '', user: localStorage.getItem('user') || '', familias: [], itens: [], resumo: null, quantidades: {} };

const $ = (sel) => document.querySelector(sel);
const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text !== undefined) e.textContent = text; return e; };

const MOCK = {
  familias: [
    { id: 1, nome_responsavel: 'Maria Silva', endereco: 'Rua das Acácias, 120', bairro: 'Centro', composicao_familiar: 4, prioridade: 'alta', ativo: true },
    { id: 2, nome_responsavel: 'João Pereira', endereco: 'Rua do Mercado, 45', bairro: 'Vila Nova', composicao_familiar: 3, prioridade: 'media', ativo: true },
    { id: 3, nome_responsavel: 'Ana Costa', endereco: 'Travessa São José, 8', bairro: 'Centro', composicao_familiar: 5, prioridade: 'alta', ativo: true }
  ],
  itens: [
    { id: 1, nome: 'Arroz 5 kg', categoria: 'alimento', unidade: 'un', quantidade: 12, validade: '2027-03-31', lote: 'A12', localizacao: 'Prateleira 1' },
    { id: 2, nome: 'Leite integral 1 L', categoria: 'alimento', unidade: 'un', quantidade: 24, validade: '2026-12-12', lote: 'B07', localizacao: 'Geladeira' },
    { id: 3, nome: 'Cesta de higiene', categoria: 'higiene', unidade: 'un', quantidade: 8, validade: null, lote: 'H01', localizacao: 'Armário 2' }
  ],
  atendimentos: 0
};

function mockApi(path, options = {}) {
  const method = (options.method || 'GET').toUpperCase();
  if (path === '/auth/login') return { access_token: 'demo', token_type: 'bearer', nome: 'Ana Paula', perfil: 'coordenacao' };
  if (path === '/familias' && method === 'GET') return MOCK.familias;
  if (path === '/estoque' && method === 'GET') return MOCK.itens;
  if (path === '/relatorios/resumo') {
    return {
      familias_ativas: MOCK.familias.length,
      atendimentos_mes: MOCK.atendimentos,
      doacoes_mes: 128,
      itens_em_alerta: 1,
      itens_vencendo: MOCK.itens.filter(i => i.validade && i.validade <= '2026-12-19')
    };
  }
  if (path === '/atendimentos' && method === 'POST') {
    const body = JSON.parse(options.body || '{}');
    (body.itens || []).forEach(p => {
      const item = MOCK.itens.find(i => i.id === p.item_id);
      if (item) item.quantidade = Math.max(0, item.quantidade - p.quantidade);
    });
    MOCK.atendimentos += 1;
    return { id: MOCK.atendimentos, familia_id: body.familia_id, status: 'confirmado', data_hora: new Date().toISOString(), itens: body.itens || [] };
  }
  if (path === '/familias' && method === 'POST') {
    const body = JSON.parse(options.body || '{}');
    const nova = { id: MOCK.familias.length + 1, ativo: true, ...body };
    MOCK.familias.push(nova);
    return nova;
  }
  if (path === '/doacoes' && method === 'POST') {
    const body = JSON.parse(options.body || '{}');
    const item = MOCK.itens.find(i => i.id === body.item_id);
    if (item) item.quantidade += body.quantidade;
    return item;
  }
  throw new Error('Recurso indisponível no modo demonstração');
}

async function api(path, options = {}) {
  const headers = { 'Content-Type': 'application/json', ...(options.headers || {}) };
  if (state.token) headers.Authorization = `Bearer ${state.token}`;
  try {
    const res = await fetch(`${API}${path}`, { ...options, headers });
    const body = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(body.detail || `Erro ${res.status}`);
    return body;
  } catch (e) {
    if (String(e.message).includes('401') || String(e.message).includes('403')) throw e;
    return mockApi(path, options);
  }
}

function mostrarLogin() {
  $('#login-screen').classList.remove('hidden');
  $('#main-screen').classList.add('hidden');
}

function mostrarApp() {
  $('#login-screen').classList.add('hidden');
  $('#main-screen').classList.remove('hidden');
  $('#user-label').textContent = `${state.user} · coordenação`;
  $('#nome-usuario').textContent = state.user;
  navegar('menu');
  carregarDados();
}

function navegar(view) {
  document.querySelectorAll('.view').forEach(v => v.classList.add('hidden'));
  document.querySelectorAll('.tab').forEach(t => t.classList.toggle('active', t.dataset.view === view));
  $(`#view-${view}`).classList.remove('hidden');
}

async function carregarDados() {
  try {
    [state.familias, state.itens, state.resumo] = await Promise.all([
      api('/familias'), api('/estoque'), api('/relatorios/resumo')
    ]);
    renderMenu();
    renderEntrega();
    renderAlertas();
  } catch (e) {
    console.error(e);
    if (String(e.message).includes('401')) { localStorage.removeItem('token'); mostrarLogin(); }
  }
}

function renderMenu() {
  $('#kpi-familias').textContent = `${state.resumo.familias_ativas} ativas`;
  $('#kpi-doacoes').textContent = `${state.resumo.doacoes_mes} itens no mês`;
  $('#kpi-alertas').textContent = `${state.resumo.itens_em_alerta} em alerta`;
  $('#kpi-atendimentos').textContent = `${state.resumo.atendimentos_mes} no mês`;
}

function renderEntrega() {
  const sel = $('#familia');
  sel.innerHTML = '';
  state.familias.forEach(f => {
    const opt = el('option', '', `${f.nome_responsavel} · ${f.composicao_familiar} pessoas · prioridade ${f.prioridade}`);
    opt.value = f.id;
    sel.appendChild(opt);
  });
  const box = $('#itens-entrega');
  box.innerHTML = '';
  state.quantidades = {};
  state.itens.forEach(item => {
    state.quantidades[item.id] = 0;
    const row = el('div', 'item');
    const info = el('div', 'info');
    info.appendChild(el('b', '', item.nome));
    info.appendChild(el('small', '', `Validade: ${item.validade || 'não se aplica'} · Lote ${item.lote || '-'}`));
    const badge = el('span', item.quantidade > 0 ? 'badge ok' : 'badge danger', `Disponível: ${item.quantidade}`);
    info.appendChild(badge);
    const qty = el('div', 'qty');
    const menos = el('button', '', '−');
    const input = el('input');
    input.type = 'number'; input.min = '0'; input.value = '0'; input.setAttribute('aria-label', `Quantidade de ${item.nome}`);
    const mais = el('button', '', '+');
    menos.onclick = () => { input.value = Math.max(0, Number(input.value) - 1); atualizarResumo(); };
    mais.onclick = () => { input.value = Number(input.value) + 1; atualizarResumo(); };
    input.oninput = atualizarResumo;
    qty.append(menos, input, mais);
    row.append(info, qty);
    box.appendChild(row);
  });
  atualizarResumo();
}

function atualizarResumo() {
  const inputs = document.querySelectorAll('#itens-entrega input');
  let total = 0;
  state.itens.forEach((item, i) => {
    state.quantidades[item.id] = Number(inputs[i]?.value || 0);
    total += state.quantidades[item.id];
  });
  $('#resumo-entrega').textContent = `Resumo: ${total} item(ns) · baixa automática no estoque`;
}

function renderAlertas() {
  const box = $('#alertas');
  box.innerHTML = '';
  const vencendo = state.resumo.itens_vencendo || [];
  if (!vencendo.length) {
    const a = el('div', 'alert info');
    a.innerHTML = '<span class="ic">ℹ️</span><div><b>Nenhum item vencendo</b><span>Estoque dentro do prazo.</span></div>';
    box.appendChild(a);
  }
  vencendo.forEach(item => {
    const a = el('div', 'alert warn');
    a.innerHTML = `<span class="ic">⏰</span><div><b>${item.nome} vence em breve</b><span>Validade: ${item.validade} · ${item.quantidade} unidade(s)</span></div>`;
    box.appendChild(a);
  });
  const semEstoque = state.itens.filter(i => i.quantidade <= 0);
  semEstoque.forEach(item => {
    const a = el('div', 'alert danger');
    a.innerHTML = `<span class="ic">⚠️</span><div><b>${item.nome} em falta</b><span>Saldo zero · incluir na próxima campanha</span></div>`;
    box.appendChild(a);
  });
  $('#r-familias').textContent = state.resumo.familias_ativas;
  $('#r-atendimentos').textContent = state.resumo.atendimentos_mes;
  $('#r-doacoes').textContent = state.resumo.doacoes_mes;
  $('#r-alertas').textContent = state.resumo.itens_em_alerta;
}

$('#btn-login').onclick = async () => {
  $('#login-error').textContent = '';
  try {
    const dados = await api('/auth/login', { method: 'POST', body: JSON.stringify({ email: $('#email').value, senha: $('#senha').value }) });
    state.token = dados.access_token;
    state.user = dados.nome;
    localStorage.setItem('token', state.token);
    localStorage.setItem('user', state.user);
    mostrarApp();
  } catch (e) {
    $('#login-error').textContent = e.message;
  }
};

$('#btn-logout').onclick = () => {
  localStorage.removeItem('token');
  localStorage.removeItem('user');
  state.token = '';
  mostrarLogin();
};

document.querySelectorAll('.tab').forEach(t => t.onclick = () => navegar(t.dataset.view));
document.querySelectorAll('[data-go]').forEach(b => b.onclick = () => navegar(b.dataset.go));

$('#btn-confirmar').onclick = async () => {
  $('#entrega-msg').textContent = '';
  const familia_id = Number($('#familia').value);
  const itens = state.itens
    .filter(i => (state.quantidades[i.id] || 0) > 0)
    .map(i => ({ item_id: i.id, quantidade: state.quantidades[i.id] }));
  if (!familia_id || !itens.length) {
    $('#entrega-msg').textContent = 'Selecione a família e pelo menos um item.';
    return;
  }
  try {
    const r = await api('/atendimentos', { method: 'POST', body: JSON.stringify({ familia_id, itens }) });
    $('#entrega-msg').textContent = `Entrega registrada com sucesso (#${r.id}).`;
    await carregarDados();
  } catch (e) {
    $('#entrega-msg').textContent = e.message;
  }
};

$('#btn-exportar').onclick = () => {
  const rows = [['indicador', 'valor'], ['familias_ativas', state.resumo.familias_ativas], ['atendimentos_mes', state.resumo.atendimentos_mes], ['doacoes_mes', state.resumo.doacoes_mes], ['itens_em_alerta', state.resumo.itens_em_alerta]];
  const csv = rows.map(r => r.join(';')).join('\n');
  const blob = new Blob([csv], { type: 'text/csv' });
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = 'relatorio-rede-solidaria.csv';
  a.click();
  $('#export-msg').textContent = 'Relatório exportado.';
};

const params = new URLSearchParams(location.search);

function alternarFonte() {
  const ativo = document.body.classList.toggle('font-large');
  $('#btn-font').setAttribute('aria-pressed', String(ativo));
  localStorage.setItem('fontLarge', ativo ? '1' : '0');
}
function alternarContraste() {
  const ativo = document.body.classList.toggle('high-contrast');
  $('#btn-contrast').setAttribute('aria-pressed', String(ativo));
  localStorage.setItem('highContrast', ativo ? '1' : '0');
}
if (localStorage.getItem('fontLarge') === '1') { document.body.classList.add('font-large'); $('#btn-font').setAttribute('aria-pressed', 'true'); }
if (localStorage.getItem('highContrast') === '1') { document.body.classList.add('high-contrast'); $('#btn-contrast').setAttribute('aria-pressed', 'true'); }
if (params.get('a11y') === '1') { document.body.classList.add('font-large', 'high-contrast'); $('#btn-font').setAttribute('aria-pressed', 'true'); $('#btn-contrast').setAttribute('aria-pressed', 'true'); }
$('#btn-font').onclick = alternarFonte;
$('#btn-contrast').onclick = alternarContraste;

async function iniciarDemo() {
  try {
    const dados = await api('/auth/login', { method: 'POST', body: JSON.stringify({ email: 'coordenacao@rede.org', senha: 'RedeSolidaria#2026' }) });
    state.token = dados.access_token;
    state.user = dados.nome;
    localStorage.setItem('token', state.token);
    localStorage.setItem('user', state.user);
    mostrarApp();
    const view = params.get('view');
    if (view) navegar(view);
  } catch (e) {
    $('#login-error').textContent = e.message;
  }
}

if (params.get('demo') === '1') iniciarDemo();
else if (state.token) mostrarApp();
else mostrarLogin();

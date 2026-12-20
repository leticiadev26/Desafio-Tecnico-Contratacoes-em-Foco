'use strict';

// O navegador monta os elementos com textContent: dados externos nunca viram HTML.
const byId = (id) => document.getElementById(id);
const number = new Intl.NumberFormat('pt-BR');
let currentContracts = [];
let currentPage = 1;
const rowsPerPage = 15;
const names = {
  contratacoes: '1 · Contratações — listagem',
  contratacao_id: '1.1 · Contratação — por ID',
  itens: '2 · Itens — listagem',
  item_id: '2.1 · Itens — por ID',
  resultados: '3 · Resultados — listagem',
  resultado_id: '3.1 · Resultados — por ID',
};

function element(tag, text, className) {
  const item = document.createElement(tag);
  if (text !== undefined) item.textContent = text;
  if (className) item.className = className;
  return item;
}

function dateLocal(date) {
  return `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, '0')}-${String(date.getDate()).padStart(2, '0')}`;
}
const end = new Date();
end.setDate(end.getDate() - 1);
const start = new Date(end);
start.setDate(start.getDate() - 6);
byId('inicio').value = dateLocal(start);
byId('fim').value = dateLocal(end);

function counts(rows, key) {
  const grouped = new Map();
  rows.forEach((row) => {
    const label = String(row[key] || 'Não informado');
    grouped.set(label, (grouped.get(label) || 0) + 1);
  });
  return [...grouped.entries()].sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0], 'pt-BR'));
}

function drawBars(id, data, limit = 8) {
  const target = byId(id);
  target.replaceChildren();
  if (!data.length) {
    target.append(element('p', 'Nenhum registro obtido para esta consulta.'));
    return;
  }
  const max = data[0][1];
  data.slice(0, limit).forEach(([label, count]) => {
    const row = element('div', undefined, 'bar-row');
    const legend = element('div', undefined, 'bar-label');
    legend.append(element('span', label), element('strong', number.format(count)));
    const track = element('div', undefined, 'track');
    const bar = element('div', undefined, 'bar');
    bar.style.width = `${100 * count / max}%`;
    track.append(bar);
    row.append(legend, track);
    target.append(row);
  });
}

// O gráfico usa somente os itens obtidos na consulta, sem estimar o universo.
function drawDonut(id, data) {
  const target = byId(id);
  target.replaceChildren();
  if (!data.length) {
    target.append(element('p', 'Nenhum registro obtido para esta consulta.'));
    return;
  }

  const colors = ['#315bc3', '#6988dc', '#37a59c', '#e4a24d', '#b85b91', '#8692a4'];
  const categories = data.slice(0, 5);
  if (data.length > 5) {
    categories.push(['Outros', data.slice(5).reduce((sum, item) => sum + item[1], 0)]);
  }
  const total = data.reduce((sum, item) => sum + item[1], 0);
  let accumulated = 0;
  const stops = categories.map(([, count], index) => {
    const start = accumulated / total * 100;
    accumulated += count;
    return `${colors[index]} ${start}% ${accumulated / total * 100}%`;
  });
  const ring = element('div', undefined, 'rosca');
  ring.style.background = `conic-gradient(${stops.join(', ')})`;
  ring.setAttribute('aria-hidden', 'true');
  const center = element('div', undefined, 'rosca-centro');
  center.append(element('strong', number.format(total)), element('span', 'itens obtidos'));
  ring.append(center);

  const legend = element('ul', undefined, 'rosca-legenda');
  categories.forEach(([label, count], index) => {
    const item = element('li');
    const dot = element('span', undefined, 'rosca-cor');
    dot.style.background = colors[index];
    dot.setAttribute('aria-hidden', 'true');
    const description = `${label}: ${number.format(count)} (${(count / total * 100).toLocaleString('pt-BR', { maximumFractionDigits: 1 })}%)`;
    item.append(dot, element('span', description));
    legend.append(item);
  });
  target.append(ring, legend);
}

function showContracts() {
  const filter = byId('filtro-orgao').value;
  const rows = currentContracts.filter((row) => !filter || (row.orgaoEntidadeRazaoSocial || 'Não informado') === filter);
  const totalPages = Math.max(1, Math.ceil(rows.length / rowsPerPage));
  currentPage = Math.min(Math.max(currentPage, 1), totalPages);
  const start = (currentPage - 1) * rowsPerPage;
  const end = Math.min(start + rowsPerPage, rows.length);
  drawBars('grafico-orgao', counts(rows, 'orgaoEntidadeRazaoSocial'));
  byId('filtro-ativo').textContent = `Filtro de órgão: ${filter || 'todos'} · ${number.format(rows.length)} contratação(ões) no período selecionado. Os cartões e a cobertura mantêm o total coletado.`;
  const table = byId('tabela-contratacoes');
  table.replaceChildren();
  rows.forEach((row, index) => {
    const tr = element('tr');
    if (index < start || index >= end) tr.className = 'fora-da-pagina';
    [row.idCompra, row.orgaoEntidadeRazaoSocial, row.unidadeOrgaoUfSigla, row.dataPublicacaoPncp, row.situacaoCompraNomePncp].forEach((value) => tr.append(element('td', value ?? 'Não informado')));
    table.append(tr);
  });
  byId('resumo-pagina').textContent = rows.length
    ? `Exibindo ${number.format(start + 1)}–${number.format(end)} de ${number.format(rows.length)} · até 15 por página`
    : 'Nenhuma contratação encontrada para este filtro.';
  byId('numero-pagina').textContent = `Página ${currentPage} de ${totalPages}`;
  byId('pagina-anterior').disabled = currentPage === 1;
  byId('pagina-proxima').disabled = currentPage === totalPages;
}

function render(result) {
  const data = result.dados;
  const p = result.parametros;
  byId('subtitulo').textContent = `${p.inicio} a ${p.fim} · modalidade ${p.modalidade} nas contratações · ${p.cnpj ? `CNPJ do órgão ${p.cnpj}` : 'todos os órgãos'} · até ${p.paginas} página(s) por listagem`;
  byId('extracao').textContent = `${result.extraido_em_utc} (UTC)`;
  const cards = byId('cards');
  cards.replaceChildren();
  [['contratacoes', 'Contratações', 'Publicadas no período'], ['itens', 'Itens', 'Incluídos no período'], ['resultados', 'Resultados', 'Com data de resultado no período']].forEach(([key, title, sub]) => {
    const card = element('article', undefined, 'card');
    card.append(element('small', title), element('strong', number.format(data[key].length)), element('span', sub));
    cards.append(card);
  });
  currentContracts = data.contratacoes;
  currentPage = 1;
  const selector = byId('filtro-orgao');
  selector.replaceChildren(new Option('Todos os órgãos', ''));
  counts(currentContracts, 'orgaoEntidadeRazaoSocial').forEach(([label]) => selector.add(new Option(label, label)));
  showContracts();
  drawDonut('grafico-tipo', counts(data.itens, 'materialOuServicoNome'));
  drawBars('grafico-situacao', counts(data.resultados, 'situacaoCompraItemResultadoNome'));
  const table = byId('cobertura');
  table.replaceChildren();
  ['contratacoes', 'contratacao_id', 'itens', 'item_id', 'resultados', 'resultado_id'].forEach((key) => {
    const c = result.cobertura[key];
    let status, note;
    if ('paginas_consultadas' in c) {
      status = c.erro ? 'Falha ou coleta parcial' : (c.completa ? 'Páginas concluídas' : 'Limitada por páginas');
      note = `${c.paginas_consultadas} página(s); ${number.format(c.registros_obtidos)} registro(s) após remoção de ${c.duplicatas_exatas} duplicata(s) exata(s). API informou ${c.total_informado ?? 'total desconhecido'} registro(s) e ${c.paginas_informadas ?? 'quantidade desconhecida de'} página(s).${c.erro ? ` Erro: ${c.erro}` : ''}`;
    } else {
      status = c.tentativas ? `${c.sucessos}/${c.tentativas} chamadas concluídas` : 'Sem identificador para consultar';
      note = `Amostra idCompra: ${c.amostra_ids.join(', ') || 'nenhuma'}; ${c.registros_retornados} registro(s) retornado(s).${c.erros.length ? ` Falhas: ${c.erros.map((e) => `${e.idCompra}: ${e.erro}`).join('; ')}` : ''}`;
    }
    const tr = element('tr');
    [names[key], status, note].forEach((value) => tr.append(element('td', value)));
    table.append(tr);
  });
  byId('painel').hidden = false;
}

byId('formulario').addEventListener('submit', async (event) => {
  event.preventDefault();
  const button = byId('consultar');
  const status = byId('estado');
  button.disabled = true;
  byId('painel').hidden = true;
  status.textContent = 'Consultando a API. Isso pode levar alguns minutos; aguarde…';
  const request = {
    inicio: byId('inicio').value,
    fim: byId('fim').value,
    modalidade: byId('modalidade').value,
    cnpj: byId('cnpj').value,
    paginas: byId('paginas').value,
  };
  try {
    const response = await fetch('/api/consultar', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(request),
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result.erro || 'Não foi possível consultar.');
    render(result);
    status.textContent = 'Consulta encerrada. Confira a cobertura e as eventuais falhas no relatório.';
  } catch (error) {
    status.textContent = `Não foi possível gerar o relatório: ${error.message}`;
  } finally {
    button.disabled = false;
  }
});
byId('imprimir').addEventListener('click', () => window.print());
byId('filtro-orgao').addEventListener('change', () => {
  currentPage = 1;
  showContracts();
});
byId('pagina-anterior').addEventListener('click', () => {
  currentPage -= 1;
  showContracts();
});
byId('pagina-proxima').addEventListener('click', () => {
  currentPage += 1;
  showContracts();
});

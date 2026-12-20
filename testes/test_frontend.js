'use strict';

// Testa paginação e gráfico com elementos simulados, sem acessar a API.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');

class Element {
  constructor() {
    this.children = [];
    this.events = {};
    this.style = {};
    this.value = '';
    this.className = '';
  }
  append(...children) { this.children.push(...children); }
  replaceChildren(...children) { this.children = children; }
  setAttribute() {}
  addEventListener(name, callback) { this.events[name] = callback; }
}

const elements = new Map();
const document = {
  getElementById(id) {
    if (!elements.has(id)) elements.set(id, new Element());
    return elements.get(id);
  },
  createElement() { return new Element(); },
};
const context = vm.createContext({ document, window: {}, Intl, Date, Map, console });
const source = fs.readFileSync('web/app.js', 'utf8');
vm.runInContext(source + `
  currentContracts = Array.from({ length: 16 }, (_, i) => ({ idCompra: String(i), orgaoEntidadeRazaoSocial: 'Órgão' }));
  showContracts();
`, context);

const table = document.getElementById('tabela-contratacoes');
const visible = () => table.children.filter((row) => row.className !== 'fora-da-pagina').length;
assert.equal(visible(), 15);
assert.equal(document.getElementById('pagina-anterior').disabled, true);
document.getElementById('pagina-proxima').events.click();
assert.equal(visible(), 1);
assert.equal(document.getElementById('pagina-proxima').disabled, true);
document.getElementById('filtro-orgao').events.change();
assert.equal(visible(), 15);
vm.runInContext("drawDonut('grafico-tipo', [['Material', 3], ['Serviço', 1]])", context);
assert.equal(document.getElementById('grafico-tipo').children.length, 2);
console.log('Paginação e gráfico: verificações aprovadas.');

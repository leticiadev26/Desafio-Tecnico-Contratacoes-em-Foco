"""Servidor local e coleta documentada da API Compras.gov.br."""
from __future__ import annotations

import datetime as dt
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASE = 'https://dadosabertos.compras.gov.br/modulo-contratacoes/'
ENDPOINTS = {
    'contratacoes': '1_consultarContratacoes_PNCP_14133',
    'contratacao_id': '1.1_consultarContratacoes_PNCP_14133_Id',
    'itens': '2_consultarItensContratacoes_PNCP_14133',
    'item_id': '2.1_consultarItensContratacoes_PNCP_14133_Id',
    'resultados': '3_consultarResultadoItensContratacoes_PNCP_14133',
    'resultado_id': '3.1_consultarResultadoItensContratacoes_PNCP_14133_Id',
}
FIELDS = {
    'contratacoes': (
        'idCompra', 'numeroControlePNCP', 'orgaoEntidadeRazaoSocial',
        'unidadeOrgaoUfSigla', 'modalidadeNome', 'situacaoCompraNomePncp',
        'valorTotalEstimado', 'dataPublicacaoPncp',
    ),
    'itens': (
        'idCompra', 'idCompraItem', 'numeroControlePNCPCompra',
        'numeroItemPncp', 'materialOuServicoNome', 'situacaoCompraItemNome',
        'valorTotal', 'dataInclusaoPncp',
    ),
    'resultados': (
        'idCompra', 'idCompraItem', 'numeroControlePNCPCompra',
        'sequencialResultado', 'situacaoCompraItemResultadoNome',
        'valorTotalHomologado', 'dataResultadoPncp',
    ),
}


def valid_date(value):
    if not isinstance(value, str) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}', value):
        raise ValueError('Informe datas válidas no formato AAAA-MM-DD.')
    try:
        return dt.date.fromisoformat(value)
    except ValueError as exc:
        raise ValueError('Informe datas válidas no formato AAAA-MM-DD.') from exc


def validate(params):
    if not isinstance(params, dict):
        raise ValueError('Parâmetros inválidos.')
    start, end = valid_date(params.get('inicio')), valid_date(params.get('fim'))
    if start > end or (end - start).days > 365:
        raise ValueError('A data inicial deve preceder a final e o intervalo deve ter até 366 dias.')
    try:
        modality = int(str(params.get('modalidade', '')))
        pages = int(str(params.get('paginas', '')))
    except ValueError as exc:
        raise ValueError('Modalidade e limite de páginas devem ser números inteiros.') from exc
    if not 1 <= modality <= 999 or not 1 <= pages <= 10:
        raise ValueError('Use código de modalidade entre 1 e 999 e limite entre 1 e 10 páginas.')
    cnpj = str(params.get('cnpj', '')).strip()
    if cnpj and not re.fullmatch(r'\d{14}', cnpj):
        raise ValueError('O CNPJ do órgão deve conter exatamente 14 dígitos, sem pontuação.')
    return {
        'inicio': start.isoformat(),
        'fim': end.isoformat(),
        'modalidade': modality,
        'paginas': pages,
        'cnpj': cnpj,
    }


def fetch(endpoint, params):
    url = BASE + ENDPOINTS[endpoint] + '?' + urllib.parse.urlencode(params)
    req = urllib.request.Request(
        url,
        headers={
            'Accept': 'application/json',
            'User-Agent': 'RelatorioContratacoesEstudo/1.0',
        },
    )
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=20) as response:
                data = json.load(response)
            if not isinstance(data, dict) or not isinstance(data.get('resultado'), list):
                raise ValueError('A resposta não tem o formato esperado.')
            return data
        except urllib.error.HTTPError as exc:
            if exc.code not in (429, 500, 502, 503, 504) or attempt == 2:
                raise RuntimeError(f'API respondeu HTTP {exc.code}.') from exc
        except (urllib.error.URLError, TimeoutError) as exc:
            if attempt == 2:
                raise RuntimeError('Falha de conexão ou tempo limite na API.') from exc
        if attempt < 2:
            time.sleep(0.5 * 2 ** attempt)
    raise RuntimeError('Não foi possível consultar a API.')


def collect_list(name, query, max_pages):
    records, fingerprints = [], set()
    meta = {
        'endpoint': ENDPOINTS[name],
        'parametros': dict(query),
        'paginas_consultadas': 0,
        'total_informado': None,
        'paginas_informadas': None,
        'completa': False,
        'erro': None,
        'duplicatas_exatas': 0,
    }
    try:
        for page in range(1, max_pages + 1):
            data = fetch(name, {**query, 'pagina': page, 'tamanhoPagina': 100})
            meta['paginas_consultadas'] = page
            meta['total_informado'] = data.get('totalRegistros')
            meta['paginas_informadas'] = data.get('totalPaginas')
            for row in data['resultado']:
                if not isinstance(row, dict):
                    raise ValueError('A API retornou um registro inválido.')
                clean = {key: row.get(key) for key in FIELDS[name]}
                fingerprint = json.dumps(clean, sort_keys=True, ensure_ascii=False)
                if fingerprint not in fingerprints:
                    fingerprints.add(fingerprint)
                    records.append(clean)
                else:
                    meta['duplicatas_exatas'] += 1
            total_pages = data.get('totalPaginas')
            if isinstance(total_pages, int) and page >= total_pages:
                meta['completa'] = True
                break
            if not data['resultado'] and (total_pages is None or total_pages == 0):
                meta['completa'] = True
                break
    except (RuntimeError, ValueError, json.JSONDecodeError) as exc:
        meta['erro'] = str(exc)
    meta['registros_obtidos'] = len(records)
    return records, meta


def collect_details(records):
    # Uma amostra rastreável de compras, para limitar o tráfego e o tempo de espera.
    selected, seen = [], set()
    for row in records:
        value = row.get('idCompra')
        if value and str(value) not in seen:
            seen.add(str(value))
            selected.append(str(value))
        if len(selected) == 3:
            break
    details = {}
    for key in ('contratacao_id', 'item_id', 'resultado_id'):
        report = {'endpoint': ENDPOINTS[key], 'tipo': 'idCompra', 'amostra_ids': selected,
                  'tentativas': 0, 'sucessos': 0, 'registros_retornados': 0, 'erros': []}
        for identifier in selected:
            report['tentativas'] += 1
            try:
                response = fetch(key, {'tipo': 'idCompra', 'codigo': identifier})
                report['sucessos'] += 1
                report['registros_retornados'] += len(response['resultado'])
            except (RuntimeError, ValueError, json.JSONDecodeError) as exc:
                report['erros'].append({'idCompra': identifier, 'erro': str(exc)})
        details[key] = report
    return details


def run(params):
    p = validate(params)
    common = {'orgaoEntidadeCnpj': p['cnpj']} if p['cnpj'] else {}
    queries = {
        'contratacoes': {**common, 'dataPublicacaoPncpInicial': p['inicio'], 'dataPublicacaoPncpFinal': p['fim'], 'codigoModalidade': p['modalidade']},
        'itens': {**common, 'dataInclusaoPncpInicial': p['inicio'], 'dataInclusaoPncpFinal': p['fim']},
        'resultados': {**common, 'dataResultadoPncpInicial': p['inicio'], 'dataResultadoPncpFinal': p['fim']},
    }
    records, coverage = {}, {}
    for name, query in queries.items():
        records[name], coverage[name] = collect_list(name, query, p['paginas'])
    coverage.update(collect_details(records['contratacoes']))
    return {'parametros': p, 'extraido_em_utc': dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds'),
            'dados': records, 'cobertura': coverage}


class Handler(BaseHTTPRequestHandler):
    def send_data(self, status, data, content_type):
        self.send_response(status)
        self.send_header('Content-Type', content_type)
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        files = {
            '/': (ROOT / 'web' / 'index.html', 'text/html; charset=utf-8'),
            '/app.js': (ROOT / 'web' / 'app.js', 'text/javascript; charset=utf-8'),
            '/style.css': (ROOT / 'web' / 'style.css', 'text/css; charset=utf-8'),
            '/logo/govbrColorida.webp': (ROOT / 'public' / 'logo' / 'govbrColorida.webp', 'image/webp'),
        }
        path = urllib.parse.urlsplit(self.path).path
        if path not in files:
            self.send_error(404)
            return
        filename, mime = files[path]
        self.send_data(200, filename.read_bytes(), mime)

    def do_POST(self):
        if self.path != '/api/consultar':
            self.send_error(404)
            return
        origin = self.headers.get('Origin', '')
        allowed = {f'http://127.0.0.1:{self.server.server_port}', f'http://localhost:{self.server.server_port}'}
        if origin not in allowed or self.headers.get_content_type() != 'application/json':
            self.send_error(403)
            return
        try:
            length = int(self.headers.get('Content-Length', '0'))
            if not 0 < length <= 4096:
                raise ValueError('Tamanho de solicitação inválido.')
            params = json.loads(self.rfile.read(length))
            result = run(params)
            self.send_data(200, json.dumps(result, ensure_ascii=False).encode('utf-8'), 'application/json; charset=utf-8')
        except (ValueError, json.JSONDecodeError) as exc:
            self.send_data(400, json.dumps({'erro': str(exc)}, ensure_ascii=False).encode('utf-8'), 'application/json; charset=utf-8')
        except Exception:
            self.send_data(500, b'{"erro":"Falha interna na consulta."}', 'application/json; charset=utf-8')


def main():
    port = 3000
    try:
        server = ThreadingHTTPServer(('127.0.0.1', port), Handler)
    except OSError:
        sys.exit(f'Não foi possível abrir a porta {port}. Verifique se o aplicativo já está aberto.')
    print(f'Abra http://localhost:{port} no navegador. Para encerrar, pressione Ctrl+C.', flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == '__main__':
    main()

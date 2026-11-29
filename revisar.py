#!/usr/bin/env python3
"""Revisa cada sitio de sitios.json. Si falla 2 revisiones seguidas abre un aviso (issue) en este repo;
cuando vuelve, lo comenta y lo cierra. Guarda el estado en estado.json solo cuando algo cambia
(y una vez al mes, para que GitHub no apague la revisión automática por falta de actividad).
Sin llaves ni secretos: usa el token que GitHub Actions da a cada ejecución."""
import json, os, time, datetime, urllib.request, urllib.error

HERE = os.path.dirname(os.path.abspath(__file__))
SITES = json.load(open(os.path.join(HERE, 'sitios.json'), encoding='utf-8'))
STATE_F = os.path.join(HERE, 'estado.json')
REPO, TOKEN = os.environ.get('REPO', ''), os.environ.get('GH_TOKEN', '')
DRY = os.environ.get('DRY_RUN') == '1'
API = os.environ.get('GH_API', 'https://api.github.com')
now = datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0)


def probe(site):
    """(ok, codigo, ms). Web: ok con 2xx/3xx. API de Supabase: ok si responde sin error 5xx (401 sin llave es normal)."""
    last = (False, 0, 0)
    for intento in range(2):
        t0 = time.time()
        try:
            req = urllib.request.Request(site['url'], headers={'User-Agent': 'estado-sitios (GitHub Actions)'})
            with urllib.request.urlopen(req, timeout=20) as r:
                code = r.status
        except urllib.error.HTTPError as e:
            code = e.code
        except Exception:
            code = 0
        ms = int((time.time() - t0) * 1000)
        ok = (200 <= code < 400) if site.get('tipo', 'web') == 'web' else (0 < code < 500)
        last = (ok, code, ms)
        if ok:
            return last
        time.sleep(5)
    return last


def gh(method, path, body=None):
    if DRY:
        print(f'[dry] {method} {path} {json.dumps(body, ensure_ascii=False)[:160] if body else ""}')
        return {'number': 999}
    req = urllib.request.Request(f'{API}/repos/{REPO}{path}', method=method, data=json.dumps(body).encode() if body else None,
                                 headers={'Authorization': f'Bearer {TOKEN}', 'Accept': 'application/vnd.github+json', 'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read() or b'{}')


def main():
    old = json.load(open(STATE_F, encoding='utf-8')) if os.path.exists(STATE_F) else {'sitios': {}}
    prev = old.get('sitios', {})
    new, changed = {}, False
    for s in SITES:
        ok, code, ms = probe(s)
        p = prev.get(s['id'], {'estado': 'arriba', 'fallas': 0, 'desde': now.isoformat(), 'aviso': None})
        fallas = 0 if ok else p.get('fallas', 0) + 1
        estado = 'arriba' if ok else ('caido' if fallas >= 2 else p.get('estado', 'arriba'))
        e = {'nombre': s['nombre'], 'url': s['url'], 'estado': estado, 'fallas': fallas, 'codigo': code, 'ms': ms,
             'desde': p.get('desde') if estado == p.get('estado') else now.isoformat(), 'aviso': p.get('aviso')}
        if estado == 'caido' and p.get('estado') != 'caido':
            body = (f"**{s['nombre']}** no responde desde {now.strftime('%Y-%m-%d %H:%M')} UTC.\n\n"
                    f"- Dirección: {s['url']}\n- Respuesta: {code or 'sin respuesta'}\n\n"
                    "Este aviso se cierra solo cuando el sitio vuelve. @cgmillan1")
            e['aviso'] = gh('POST', '/issues', {'title': f"Caído: {s['nombre']}", 'body': body, 'labels': ['caido']}).get('number')
            changed = True
        elif estado == 'arriba' and p.get('estado') == 'caido':
            if p.get('aviso'):
                gh('POST', f"/issues/{p['aviso']}/comments", {'body': f"Volvió a funcionar a las {now.strftime('%Y-%m-%d %H:%M')} UTC (respuesta {code}, {ms} ms)."})
                gh('PATCH', f"/issues/{p['aviso']}", {'state': 'closed'})
            e['aviso'] = None
            changed = True
        if estado != p.get('estado') or (fallas > 0) != (p.get('fallas', 0) > 0):
            changed = True
        new[s['id']] = e
        print(f"{'OK ' if ok else 'MAL'} {code} {ms:>5} ms  {s['nombre']}  ({estado})")
    last_write = old.get('escrito', '2000-01-01T00:00:00+00:00')
    monthly = (now - datetime.datetime.fromisoformat(last_write)).days >= 30
    if changed or monthly or not os.path.exists(STATE_F):
        caidos = [v['nombre'] for v in new.values() if v['estado'] == 'caido']
        json.dump({'escrito': now.isoformat(), 'resumen': 'Todo funciona' if not caidos else 'Caído: ' + ', '.join(caidos), 'sitios': new},
                  open(STATE_F, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
        open(os.environ.get('GITHUB_OUTPUT', os.devnull), 'a').write('cambio=si\n')
        print('estado.json actualizado')


if __name__ == '__main__':
    main()

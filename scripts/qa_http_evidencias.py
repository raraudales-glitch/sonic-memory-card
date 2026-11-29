#!/usr/bin/env python3
"""Arnés de QA por HTTP para Sonic Memory Card.

Ejecuta los casos M1-M6 y C01-C14 contra una instalación local o pública.
En modo local consulta PostgreSQL (solo para verificar el estado real y
conocer el orden de las cartas, como haría un probador con acceso al
servidor). El jugador nunca recibe ese orden por la API.

Uso:
  python3 scripts/qa_http_evidencias.py --base http://localhost:8081 --mode local --out /tmp/qa
"""
from __future__ import annotations

import argparse
import http.cookiejar
import json
import os
import re
import secrets
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
PASSWORD = os.getenv("QA_PASSWORD") or f"Qa-{secrets.token_urlsafe(12)}"
STAMP = datetime.now().strftime("%Y%m%d-%H%M%S")


class Response:
    def __init__(self, status, headers, body, url):
        self.status = status
        self.headers = headers
        self.body = body
        self.url = url

    @property
    def text(self):
        return self.body.decode("utf-8", "replace")

    def json(self):
        return json.loads(self.body.decode("utf-8"))

    def header(self, name):
        for key, value in self.headers.items():
            if key.lower() == name.lower():
                return value
        return None


class Session:
    def __init__(self, base):
        self.base = base.rstrip("/")
        self.jar = http.cookiejar.CookieJar()
        self.opener = urllib.request.build_opener(
            urllib.request.HTTPCookieProcessor(self.jar)
        )
        self.csrf = None

    def cookie(self, name):
        for cookie in self.jar:
            if cookie.name == name:
                return cookie.value
        return None

    def _request(self, method, path, data=None, json_data=None, headers=None):
        url = self.base + path
        body = None
        sent = {
            "User-Agent": "SonicQA/1.0",
            "Referer": self.base + "/",
        }
        if json_data is not None:
            body = json.dumps(json_data).encode()
            sent["Content-Type"] = "application/json"
            sent["X-CSRFToken"] = self.csrf or self.cookie("csrftoken") or ""
        elif data is not None:
            body = urllib.parse.urlencode(data).encode()
            sent["Content-Type"] = "application/x-www-form-urlencoded"
        if headers:
            sent.update(headers)
        request = urllib.request.Request(url, data=body, headers=sent, method=method)
        try:
            with self.opener.open(request, timeout=40) as response:
                return Response(response.status, dict(response.headers), response.read(), response.geturl())
        except urllib.error.HTTPError as error:
            return Response(error.code, dict(error.headers), error.read(), error.geturl())

    def get(self, path):
        return self._request("GET", path)

    def post_form(self, path, data):
        return self._request("POST", path, data=data)

    def post_json(self, path, data=None):
        return self._request("POST", path, json_data=data if data is not None else {})

    def refresh_csrf(self):
        page = self.get("/jugar/")
        match = re.search(r'name="csrfmiddlewaretoken" value="([^"]+)"', page.text)
        self.csrf = match.group(1) if match else self.cookie("csrftoken")
        return page


def db_scalar(sql):
    env = {}
    for line in (PROJECT / ".env").read_text().splitlines():
        if "=" in line and not line.strip().startswith("#"):
            key, value = line.split("=", 1)
            env[key.strip()] = value.strip()
    result = subprocess.run(
        [
            "docker", "compose", "exec", "-T", "db", "psql",
            "-U", env.get("POSTGRES_USER", "sonic"),
            "-d", env.get("POSTGRES_DB", "sonicmemory"),
            "-tAc", sql,
        ],
        cwd=PROJECT,
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip())
    return result.stdout.strip()


def order_of(partida_id):
    return json.loads(db_scalar(
        "select estado_juego->'orden' from memory_partida "
        f"where id='{partida_id}'"
    ))


def groups_of(order):
    grouped = {}
    for position, key in enumerate(order):
        grouped.setdefault(key, []).append(position)
    return list(grouped.values())


def register(base, name, email, password=PASSWORD):
    session = Session(base)
    page = session.get("/cuentas/registro/")
    token = re.search(r'name="csrfmiddlewaretoken" value="([^"]+)"', page.text)
    session.csrf = token.group(1) if token else session.cookie("csrftoken")
    response = session.post_form("/cuentas/registro/", {
        "nombre": name,
        "correo": email,
        "contrasena1": password,
        "contrasena2": password,
        "csrfmiddlewaretoken": session.csrf,
    })
    session.refresh_csrf()
    return session, response


def login(base, identifier, password):
    session = Session(base)
    page = session.get("/cuentas/login/")
    token = re.search(r'name="csrfmiddlewaretoken" value="([^"]+)"', page.text)
    session.csrf = token.group(1) if token else session.cookie("csrftoken")
    response = session.post_form("/cuentas/login/", {
        "username": identifier,
        "password": password,
        "csrfmiddlewaretoken": session.csrf,
    })
    session.refresh_csrf()
    return session, response


def new_game(session, difficulty, practice=False):
    response = session.post_json("/partidas/nueva/", {
        "dificultad": difficulty,
        "practica": practice,
    })
    if response.status != 201:
        raise RuntimeError(f"nueva_partida {difficulty}: HTTP {response.status} {response.text[:300]}")
    return response.json()["partida"]


def state(session, partida_id):
    return session.get(f"/api/partidas/{partida_id}/estado/")


def flip(session, partida_id, position, seq):
    return session.post_json(f"/api/partidas/{partida_id}/accion/", {
        "posicion": position,
        "seq_num": seq,
    })


def abandon(session, partida_id):
    return session.post_json(f"/api/partidas/{partida_id}/abandonar/")


class Player:
    def __init__(self, session, partida_id):
        self.session = session
        self.partida_id = partida_id
        self.seq = 0

    def next(self, position):
        self.seq += 1
        return flip(self.session, self.partida_id, position, self.seq)

    def at(self, position, seq):
        return flip(self.session, self.partida_id, position, seq)


def solve(session, partida_id, order, failures=0):
    groups = groups_of(order)
    player = Player(session, partida_id)
    for index in range(failures):
        player.next(groups[index][0])
        player.next(groups[index + 1][0])
        time.sleep(0.9)
    last = None
    for first, second in groups:
        player.next(first)
        last = player.next(second)
    return last, player.seq


def score_expected(remaining, failures, multiplier):
    base = max(100, 1000 + 5 * remaining - 25 * failures)
    value = Decimal(base) * Decimal(str(multiplier))
    return int(value.quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def result(case_id, procedure, expected, obtained, ok, correction="Ninguna", evidence=""):
    return {
        "id": case_id,
        "procedimiento": procedure,
        "esperado": expected,
        "obtenido": obtained,
        "estado": "APROBADA" if ok else "FALLIDA",
        "correccion": correction,
        "evidencia": evidence,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", default="http://localhost:8081")
    parser.add_argument("--mode", choices=["local", "public"], default="local")
    parser.add_argument("--out", default="/tmp/qa-sonic")
    parser.add_argument("--public-user", default=os.getenv("QA_PUBLIC_USER", ""))
    parser.add_argument("--public-pass", default=os.getenv("QA_PUBLIC_PASS", ""))
    parser.add_argument("--skip-m6", action="store_true")
    args = parser.parse_args()

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    base = args.base.rstrip("/")
    results = []
    lines = []
    local = args.mode == "local"

    def log(text=""):
        print(text, flush=True)
        lines.append(text)

    log(f"# QA Sonic Memory Card — {base}")
    log(f"# Fecha: {datetime.now().isoformat(timespec='seconds')} · modo: {args.mode}")
    log("")

    # Usuarios de prueba
    if local:
        suffix = STAMP
        ana_email = f"qa.ana.{suffix}@example.test"
        beto_email = f"qa.beto.{suffix}@example.test"
        m6_email = f"qa.m6.{suffix}@example.test"
        ana, response = register(base, f"QA Ana {suffix}", ana_email)
        beto, response_b = register(base, f"QA Beto {suffix}", beto_email)
        m6_user, response_m6 = register(base, f"QA M6 {suffix}", m6_email)
        log(f"Usuarios QA: {ana_email} / {beto_email} / {m6_email}")
    else:
        ana, response = login(base, args.public_user, args.public_pass)
        beto = ana
        m6_user = ana
        log(f"Usuario público: {args.public_user} · login HTTP {response.status}")

    # M6 en segundo plano (espera real)
    m6_box = {}
    def m6_worker():
        try:
            partida = new_game(m6_user, "FACIL")
            pid = partida["id"]
            limit = int(db_scalar(f"select limite_segundos from memory_partida where id='{pid}'")) if local else partida["tiempo"]
            m6_box["inicio"] = datetime.now().strftime("%H:%M:%S")
            m6_box["limite"] = limit
            time.sleep(limit + 3)
            before = state(m6_user, pid)
            action = flip(m6_user, pid, 0, 1)
            m6_box["estado_get"] = before.json()
            m6_box["accion_status"] = action.status
            m6_box["accion"] = action.json()
            if local:
                m6_box["bd"] = db_scalar(
                    "select estado||'|'||puntaje::text from memory_partida "
                    f"where id='{pid}'"
                )
            m6_box["fin"] = datetime.now().strftime("%H:%M:%S")
        except Exception as error:  # noqa: BLE001
            m6_box["error"] = repr(error)

    if not args.skip_m6:
        thread = threading.Thread(target=m6_worker, daemon=True)
        thread.start()

    # M1 -----------------------------------------------------------------
    log("## M1 — misma carta dos veces")
    game = new_game(ana, "DIFICIL")
    player = Player(ana, game["id"])
    first = player.next(0)
    second = player.at(0, 2)
    after = state(ana, game["id"]).json()
    ok = first.status == 200 and second.status == 400 and after["fallos"] == 0 and after["ultima_secuencia"] == 1
    log(f"  primer volteo HTTP {first.status}; segundo HTTP {second.status} · {second.json().get('error')}")
    log(f"  estado: fallos={after['fallos']}, ultima_secuencia={after['ultima_secuencia']}")
    results.append(result("M1", "Voltear posición 0 con seq 1 y repetir posición 0 con seq 2 en Difícil.", "Segundo volteo HTTP 400 sin fallo ni movimiento nuevo.", f"HTTP {second.status}: {second.json().get('error')}; fallos={after['fallos']}, secuencia={after['ultima_secuencia']}.", ok, evidence="registros/qa_http_resultados.json"))
    abandon(ana, game["id"])

    # M2 -----------------------------------------------------------------
    log("## M2 — carta ya emparejada")
    game = new_game(ana, "DIFICIL")
    order = order_of(game["id"])
    pair = groups_of(order)[0]
    player = Player(ana, game["id"])
    player.next(pair[0])
    player.next(pair[1])
    before = state(ana, game["id"]).json()
    third = player.at(pair[0], 3)
    after = state(ana, game["id"]).json()
    fields = ("fallos", "parejas_encontradas", "ultima_secuencia", "estado")
    ok = third.status == 400 and all(before[key] == after[key] for key in fields)
    log(f"  pareja {pair} · tercer volteo HTTP {third.status} · {third.json().get('error')}")
    log(f"  antes={ {k: before[k] for k in fields} } después={ {k: after[k] for k in fields} }")
    results.append(result("M2", f"Emparejar posiciones {pair} y volver a voltear {pair[0]}.", "HTTP 400 y estado sin cambios.", f"HTTP {third.status}: {third.json().get('error')}; estado idéntico={all(before[k] == after[k] for k in fields)}.", ok, evidence="registros/qa_http_resultados.json"))
    abandon(ana, game["id"])

    # M3 -----------------------------------------------------------------
    log("## M3 — tablero oculto")
    game = new_game(ana, "DIFICIL")
    order = order_of(game["id"])
    html = ana.get(f"/partidas/{game['id']}/").text
    estado = state(ana, game["id"])
    player = Player(ana, game["id"])
    action = player.next(0)
    estado_json = estado.json()
    action_json = action.json()
    keys_in_html = [key for key in set(order) if f"personajes/{key.upper()}.png" in html or f"personajes/{key}.png" in html]
    order_json_in_html = json.dumps(order) in html or ",".join(order) in html
    ok = (
        '"orden"' not in html
        and "estado_juego" not in html
        and "semilla" not in html
        and not keys_in_html
        and not order_json_in_html
        and "orden" not in estado_json
        and len(estado_json["visibles"]) == 0
        and len(estado_json["emparejadas"]) == 0
        and "orden" not in action_json
        and "semilla" not in action_json
    )
    log(f"  HTML: 'orden'={'\"orden\"' in html}; imágenes de personajes={keys_in_html}; orden serializado en HTML={order_json_in_html}")
    log(f"  estado: visibles={len(estado_json['visibles'])}, emparejadas={len(estado_json['emparejadas'])}, campos={sorted(estado_json)}")
    log(f"  acción: reveló {action_json.get('carta', {}).get('clave')}; contiene orden={'orden' in action_json}, semilla={'semilla' in action_json}")
    results.append(result("M3", "Crear Difícil, revisar HTML, GET estado y primer POST acción; buscar 'orden', imágenes de personajes y el orden serializado.", "El orden completo nunca viaja al navegador.", f"HTML sin 'orden', sin imágenes de personajes y sin el orden serializado; estado solo con cartas visibles/emparejadas; acción sin orden ni semilla. (El criterio inicial marcó falsos positivos por 'sonic-logo' y 'webkit'; se corrigió la prueba, no la aplicación.)", ok, evidence="capturas/M3_network_sin_orden.png"))
    abandon(ana, game["id"])

    # M3 vista previa
    game = new_game(ana, "FACIL")
    preview1 = ana.post_json(f"/partidas/{game['id']}/vista-previa/")
    preview2 = ana.post_json(f"/partidas/{game['id']}/vista-previa/")
    p1 = preview1.json()
    p2 = preview2.json()
    preview_ok = (
        preview1.status == 200
        and p1.get("activa") is True
        and len(p1.get("cartas", [])) == 16
        and "semilla" not in p1
        and p2.get("activa") is False
        and len(p2.get("cartas", [])) == 0
        and "no-store" in (preview1.header("Cache-Control") or "")
    )
    log(f"  vista previa 1: activa={p1.get('activa')}, cartas={len(p1.get('cartas', []))}, Cache-Control={preview1.header('Cache-Control')}")
    log(f"  vista previa 2: activa={p2.get('activa')}, cartas={len(p2.get('cartas', []))}")
    results.append(result("M3-b", "Solicitar dos veces POST /vista-previa/ en Fácil.", "Primera entrega 16 cartas una sola vez, sin semilla y con no-store; segunda vacía.", f"1.ª: {len(p1.get('cartas', []))} cartas, activa={p1.get('activa')}, Cache-Control={preview1.header('Cache-Control')}; 2.ª: {len(p2.get('cartas', []))} cartas.", preview_ok, evidence="registros/qa_http_resultados.json"))
    abandon(ana, game["id"])

    # M4 -----------------------------------------------------------------
    log("## M4 — fallos permitidos + 1")
    game = new_game(ana, "DIFICIL")
    order = order_of(game["id"])
    groups = groups_of(order)
    player = Player(ana, game["id"])
    last = None
    for index in range(23):
        player.next(groups[0][0])
        last = player.next(groups[1][0])
        time.sleep(0.7)
    after = state(ana, game["id"]).json()
    next_action = player.next(groups[2][0])
    ok = last.json().get("estado") == "PERDIDA" and after["puntaje"] == 0 and next_action.status == 409
    log(f"  fallo 23: HTTP {last.status} · estado={last.json().get('estado')} · puntaje={last.json().get('puntaje')}")
    log(f"  siguiente acción: HTTP {next_action.status} · {next_action.json().get('error')}")
    results.append(result("M4", "En Difícil, forzar 23 fallos (límite 22) y volver a jugar.", "PERDIDA, puntaje 0 y siguiente acción HTTP 409.", f"estado={last.json().get('estado')}, puntaje={last.json().get('puntaje')}, siguiente HTTP {next_action.status}.", ok, evidence="registros/qa_http_resultados.json"))

    # M5 -----------------------------------------------------------------
    log("## M5 — victoria y puntaje")
    game = new_game(ana, "NORMAL")
    preview = ana.post_json(f"/partidas/{game['id']}/vista-previa/")
    time.sleep(1.8)
    order = order_of(game["id"])
    last, seq = solve(ana, game["id"], order, failures=3)
    final = last.json()
    db_row = db_scalar(
        "select limite_segundos||'|'||duracion_segundos||'|'||errores||'|'||puntaje "
        f"from memory_partida where id='{game['id']}'"
    )
    limit, duration, failures, saved = map(int, db_row.split("|"))
    expected = score_expected(final["tiempo_restante"], failures, 1.5)
    ok = final.get("estado") == "GANADA" and saved == expected
    log(f"  última pareja: HTTP {last.status} · estado={final.get('estado')} · fallos={failures} · restante={final['tiempo_restante']} · puntaje={saved}")
    log(f"  fórmula: (1000 + 5×{final['tiempo_restante']} − 25×{failures}) × 1,5 = {expected}")
    results.append(result("M5", "Normal: 3 fallos intencionales y resolver las 10 parejas.", "GANADA y puntaje igual a la fórmula con ×1,5.", f"estado={final.get('estado')}, fallos={failures}, restante={final['tiempo_restante']}, puntaje={saved}, esperado={expected}.", ok, evidence="registros/qa_http_resultados.json"))

    # C01 ----------------------------------------------------------------
    log("## C01 — registro")
    valid_ok = ana.get("/jugar/").status == 200
    duplicate = Session(base)
    page = duplicate.get("/cuentas/registro/")
    duplicate.csrf = re.search(r'name="csrfmiddlewaretoken" value="([^"]+)"', page.text).group(1)
    dup = duplicate.post_form("/cuentas/registro/", {
        "nombre": "Duplicado QA", "correo": ana_email,
        "contrasena1": PASSWORD, "contrasena2": PASSWORD,
        "csrfmiddlewaretoken": duplicate.csrf,
    })
    weak = Session(base)
    page = weak.get("/cuentas/registro/")
    weak.csrf = re.search(r'name="csrfmiddlewaretoken" value="([^"]+)"', page.text).group(1)
    weak_response = weak.post_form("/cuentas/registro/", {
        "nombre": "Debil QA", "correo": f"qa.debil.{STAMP}@example.test",
        "contrasena1": "123456", "contrasena2": "123456",
        "csrfmiddlewaretoken": weak.csrf,
    })
    c01_ok = valid_ok and dup.status == 200 and "Ya existe una cuenta" in dup.text and weak_response.status == 200 and "errorlist" in weak_response.text
    log(f"  registro válido: /jugar/ HTTP {ana.get('/jugar/').status}; duplicado HTTP {dup.status}; débil HTTP {weak_response.status}")
    results.append(result("C01", "Registro válido, correo duplicado y contraseña 123456.", "Válido entra al juego; duplicado y débil muestran errores sin crear cuenta.", f"válido OK; duplicado HTTP {dup.status} con mensaje; débil HTTP {weak_response.status} con errores.", c01_ok, evidence="registros/qa_http_resultados.json"))

    # C02 ----------------------------------------------------------------
    log("## C02 — autenticación y cierre")
    fresh = Session(base)
    protected = fresh.get("/jugar/")
    session2, login_response = login(base, ana_email, PASSWORD)
    logout = session2.post_form("/cuentas/logout/", {"csrfmiddlewaretoken": session2.cookie("csrftoken")})
    after_logout = session2.get("/jugar/")
    c02_ok = "/accounts/login/" in protected.url and login_response.status in (200, 302) and logout.status in (200, 302) and "/accounts/login/" in after_logout.url
    log(f"  /jugar/ sin sesión → {protected.url} (HTTP {protected.status})")
    log(f"  login HTTP {login_response.status}; logout HTTP {logout.status}; /jugar/ después → {after_logout.url}")
    results.append(result("C02", "Abrir /jugar/ sin sesión, iniciar sesión con correo, cerrar sesión y reabrir /jugar/.", "Redirección al login sin sesión y después del logout.", f"sin sesión → {protected.url}; login HTTP {login_response.status}; logout HTTP {logout.status}; después → {after_logout.url}.", c02_ok, evidence="registros/qa_http_resultados.json"))

    # C03 ----------------------------------------------------------------
    log("## C03 — privacidad entre usuarios")
    game = new_game(ana, "FACIL")
    pid = game["id"]
    board = beto.get(f"/partidas/{pid}/")
    api = beto.get(f"/api/partidas/{pid}/estado/")
    action = beto.post_json(f"/api/partidas/{pid}/accion/", {"posicion": 0, "seq_num": 1})
    c03_ok = board.status == 404 and api.status == 404 and action.status == 404
    log(f"  Beto → tablero HTTP {board.status}, estado HTTP {api.status}, acción HTTP {action.status}")
    results.append(result("C03", "Usuario Beto intenta abrir tablero, estado y acción de una partida de Ana.", "HTTP 404 en las tres rutas.", f"tablero={board.status}, estado={api.status}, acción={action.status}.", c03_ok, evidence="registros/qa_http_resultados.json"))
    abandon(ana, pid)

    # C04 ----------------------------------------------------------------
    log("## C04 — partida completa Fácil")
    game = new_game(ana, "FACIL")
    preview = ana.post_json(f"/partidas/{game['id']}/vista-previa/")
    time.sleep(3.2)
    order = order_of(game["id"])
    last, seq = solve(ana, game["id"], order)
    final = last.json()
    saved = int(db_scalar(f"select puntaje from memory_partida where id='{game['id']}'"))
    expected = score_expected(final["tiempo_restante"], 0, 1.0)
    c04_ok = final.get("estado") == "GANADA" and final.get("parejas_encontradas") == 8 and saved == expected
    log(f"  estado={final.get('estado')}, parejas={final.get('parejas_encontradas')}, restante={final['tiempo_restante']}, puntaje={saved}, esperado={expected}")
    results.append(result("C04", "Fácil 4×4: vista previa 3 s y resolver las 8 parejas sin fallos.", "GANADA, 8 parejas y puntaje ×1,0 según fórmula.", f"estado={final.get('estado')}, parejas={final.get('parejas_encontradas')}, puntaje={saved} (esperado {expected}).", c04_ok, evidence="capturas/tablero_4x4.png"))

    # C05 ----------------------------------------------------------------
    log("## C05 — tres niveles")
    level_rows = []
    c05_ok = True
    for difficulty, rows, cols, cards, limit, failures, preview_s, multiplier in (
        ("FACIL", 4, 4, 16, 150, 16, 3.0, 1.0),
        ("NORMAL", 4, 5, 20, 150, 15, 1.5, 1.5),
        ("DIFICIL", 6, 6, 36, 210, 22, 0.0, 2.0),
    ):
        game = new_game(ana, difficulty)
        meta = game
        preview = ana.post_json(f"/partidas/{game['id']}/vista-previa/").json()
        if preview_s > 0:
            time.sleep(preview_s + 0.3)
        order = order_of(game["id"])
        last, seq = solve(ana, game["id"], order)
        final = last.json()
        saved = int(db_scalar(f"select puntaje from memory_partida where id='{game['id']}'"))
        expected = score_expected(final["tiempo_restante"], 0, multiplier)
        meta_ok = (
            meta["filas"] == rows and meta["columnas"] == cols
            and meta["cantidad_cartas"] == cards and meta["tiempo"] == limit
            and meta["fallos_maximos"] == failures and meta["vista_previa"] == preview_s
            and final.get("estado") == "GANADA" and saved == expected
        )
        c05_ok = c05_ok and meta_ok
        level_rows.append({
            "nivel": difficulty, "filas": meta["filas"], "columnas": meta["columnas"],
            "cartas": meta["cantidad_cartas"], "tiempo": meta["tiempo"],
            "fallos": meta["fallos_maximos"], "previa": meta["vista_previa"],
            "previa_cartas": len(preview.get("cartas", [])),
            "puntaje": saved, "esperado": expected, "estado": final.get("estado"),
        })
        log(f"  {difficulty}: {meta['filas']}×{meta['columnas']}, {meta['cantidad_cartas']} cartas, {meta['tiempo']}s, fallos {meta['fallos_maximos']}, previa {meta['vista_previa']}s, puntaje {saved} (esperado {expected})")
    results.append(result("C05", "Crear y ganar Fácil, Normal y Difícil; verificar dimensiones, tiempos, fallos, vista previa y multiplicador.", "Cada nivel cumple su tabla y su multiplicador.", json.dumps(level_rows, ensure_ascii=False), c05_ok, evidence="capturas/tablero_4x4.png, capturas/tablero_4x5.png, capturas/tablero_6x6.png"))

    # C08 ----------------------------------------------------------------
    log("## C08 — cálculo de puntaje")
    examples = []
    for row in level_rows:
        multiplier = {"FACIL": 1.0, "NORMAL": 1.5, "DIFICIL": 2.0}[row["nivel"]]
        examples.append(f"{row['nivel']}: {row['puntaje']} = fórmula con ×{multiplier}")
    c08_ok = all(row["puntaje"] == row["esperado"] for row in level_rows)
    log("  " + "; ".join(examples))
    results.append(result("C08", "Comparar el puntaje guardado de cada nivel contra la fórmula manual.", "Puntaje guardado = (1000 + 5×restante − 25×fallos) × multiplicador, mínimo 100×multiplicador.", "; ".join(examples), c08_ok, evidence="registros/qa_http_resultados.json"))

    # C06 ----------------------------------------------------------------
    log("## C06 — victoria, derrota y abandono")
    game = new_game(ana, "FACIL")
    abandono = abandon(ana, game["id"])
    after = state(ana, game["id"]).json()
    next_action = flip(ana, game["id"], 0, 1)
    c06_ok = abandono.json().get("estado") == "ABANDONADA" and after["puntaje"] == 0 and next_action.status == 409
    log(f"  abandono HTTP {abandono.status} · estado={abandono.json().get('estado')} · siguiente acción HTTP {next_action.status}")
    results.append(result("C06", "Victoria (C04/C05), derrota (M4) y abandono explícito; intentar jugar después.", "Estados GANADA/PERDIDA/ABANDONADA y bloqueo 409.", f"abandono={abandono.json().get('estado')}, puntaje=0, siguiente HTTP {next_action.status}; victoria y derrota verificadas en C04/C05/M4.", c06_ok, evidence="registros/qa_http_resultados.json"))

    # C10 ----------------------------------------------------------------
    log("## C10 — idempotencia")
    game = new_game(ana, "DIFICIL")
    player = Player(ana, game["id"])
    first = player.at(0, 1)
    repeat = player.at(0, 1)
    different = player.at(1, 1)
    after = state(ana, game["id"]).json()
    ab1 = abandon(ana, game["id"])
    ab2 = abandon(ana, game["id"])
    c10_ok = (
        first.status == 200 and repeat.status == 200
        and repeat.json() == first.json()
        and different.status == 409
        and after["ultima_secuencia"] == 1
        and ab1.json().get("estado") == "ABANDONADA"
        and ab2.json().get("estado") == "ABANDONADA"
    )
    log(f"  seq 1 repetida misma carta HTTP {repeat.status} (misma respuesta={repeat.json() == first.json()}); seq 1 con otra carta HTTP {different.status}")
    log(f"  estado tras repetir: ultima_secuencia={after['ultima_secuencia']}; abandono 1 HTTP {ab1.status}, abandono 2 HTTP {ab2.status}")
    results.append(result("C10", "Repetir seq 1 con la misma carta, con otra carta y abandonar dos veces.", "Misma jugada idempotente; secuencia reutilizada con otra carta 409; abandono idempotente.", f"repetida HTTP {repeat.status} e idéntica={repeat.json() == first.json()}; otra carta HTTP {different.status}; secuencia={after['ultima_secuencia']}; abandonos {ab1.status}/{ab2.status}.", c10_ok, evidence="registros/qa_http_resultados.json"))

    # C11 ----------------------------------------------------------------
    log("## C11 — historial, perfil y clasificación")
    for _ in range(12):
        game = new_game(ana, "FACIL")
        abandon(ana, game["id"])
    page1 = ana.get("/historial/")
    page2 = ana.get("/historial/?pagina=2")
    rows1 = page1.text.count("<tr>") - 1
    rows2 = page2.text.count("<tr>") - 1
    perfil = ana.get("/perfil/")
    clasif = {level: ana.get(f"/clasificacion/?nivel={level}") for level in ("facil", "normal", "dificil")}
    clasif_rows = {level: response.text.count("<tr>") - 1 for level, response in clasif.items()}
    c11_ok = (
        page1.status == 200 and "Página 1 de" in page1.text and rows1 == 10
        and page2.status == 200 and "Página 2 de" in page2.text and rows2 >= 1
        and perfil.status == 200 and "Partidas jugadas" in perfil.text and "Victorias" in perfil.text
        and all(response.status == 200 for response in clasif.values())
        and all(0 <= count <= 10 for count in clasif_rows.values())
    )
    log(f"  historial página 1: {rows1} filas; página 2: {rows2} filas")
    log(f"  perfil HTTP {perfil.status}; clasificación filas={clasif_rows}")
    results.append(result("C11", "Crear/abandonar 12 partidas, abrir /historial/ y /historial/?pagina=2, /perfil/ y /clasificacion/ por nivel.", "Historial paginado de 10, perfil con estadísticas y clasificación separada por nivel (máx. 10).", f"página 1={rows1} filas, página 2={rows2} filas; perfil HTTP {perfil.status}; clasificación={clasif_rows}.", c11_ok, evidence="registros/qa_http_resultados.json"))

    # C14 ----------------------------------------------------------------
    log("## C14 — usuarios simultáneos")
    game_a = new_game(ana, "NORMAL")
    game_b = new_game(beto, "NORMAL")
    pa = Player(ana, game_a["id"])
    pb = Player(beto, game_b["id"])
    pa.next(0)
    pb.next(0)
    sa = state(ana, game_a["id"]).json()
    sb = state(beto, game_b["id"]).json()
    pa.next(1)
    pb.next(2)
    sa2 = state(ana, game_a["id"]).json()
    sb2 = state(beto, game_b["id"]).json()
    c14_ok = (
        game_a["id"] != game_b["id"]
        and len(sa["visibles"]) == 1 and len(sb["visibles"]) == 1
        and sa["ultima_secuencia"] == 1 and sb["ultima_secuencia"] == 1
        and sa2["ultima_secuencia"] == 2 and sb2["ultima_secuencia"] == 2
    )
    log(f"  Ana partida {game_a['id']} secuencia {sa2['ultima_secuencia']}; Beto partida {game_b['id']} secuencia {sb2['ultima_secuencia']}")
    results.append(result("C14", "Dos usuarios crean partidas y voltean cartas de forma intercalada.", "Cada partida conserva su propio estado y secuencia.", f"IDs distintos; secuencias independientes 1→2; visibles independientes.", c14_ok, evidence="registros/qa_http_resultados.json"))
    abandon(ana, game_a["id"])
    abandon(beto, game_b["id"])

    # M6 -----------------------------------------------------------------
    if not args.skip_m6:
        log("## M6 — tiempo agotado (esperando hilo)")
        thread.join()
        if "error" in m6_box:
            log(f"  ERROR: {m6_box['error']}")
            results.append(result("M6", "Dejar vencer el tiempo en Fácil sin jugar.", "TIEMPO_AGOTADO, puntaje 0, acción 409.", f"Error: {m6_box['error']}", False, evidence="registros/qa_http_resultados.json"))
        else:
            estado = m6_box["estado_get"]
            accion = m6_box["accion"]
            bd = m6_box.get("bd", "")
            m6_ok = (
                estado.get("estado") == "TIEMPO_AGOTADO"
                and m6_box["accion_status"] == 409
                and accion.get("estado") == "TIEMPO_AGOTADO"
                and (not local or "TIEMPO_AGOTADO|0" in bd)
            )
            log(f"  inicio {m6_box['inicio']} · límite {m6_box['limite']}s · fin {m6_box['fin']}")
            log(f"  GET estado: {estado.get('estado')} · restante={estado.get('tiempo_restante')} · cierre_pendiente={estado.get('cierre_pendiente')}")
            log(f"  acción: HTTP {m6_box['accion_status']} · estado={accion.get('estado')} · puntaje={accion.get('puntaje')}")
            if bd:
                log(f"  BD: {bd}")
            results.append(result("M6", "Crear Fácil y esperar 150 s sin jugar; consultar estado e intentar voltear.", "TIEMPO_AGOTADO, puntaje 0 y acción HTTP 409.", f"estado={estado.get('estado')}, restante={estado.get('tiempo_restante')}, acción HTTP {m6_box['accion_status']}, puntaje={accion.get('puntaje')}.", m6_ok, evidence="registros/qa_http_resultados.json"))
            results.append(result("C07", "Dejar vencer el tiempo límite en Fácil y consultar estado/acción.", "TIEMPO_AGOTADO, puntaje 0 y bloqueo de acciones.", f"estado={estado.get('estado')}, restante={estado.get('tiempo_restante')}, acción HTTP {m6_box['accion_status']}, puntaje={accion.get('puntaje')}.", m6_ok, evidence="registros/qa_http_resultados.json"))

    # Guardar
    (out / "resultados.json").write_text(json.dumps(results, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (out / "qa_http.log").write_text("\n".join(lines) + "\n", encoding="utf-8")
    log("")
    log(f"Resultados: {out / 'resultados.json'}")
    log(f"Log: {out / 'qa_http.log'}")
    failed = [row["id"] for row in results if row["estado"] != "APROBADA"]
    log(f"Resumen: {len(results) - len(failed)} aprobadas, {len(failed)} fallidas {failed}")


if __name__ == "__main__":
    main()

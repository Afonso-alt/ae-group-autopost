#!/usr/bin/env python3
"""Publica no Instagram (API oficial da Meta) o que estiver na hora em agenda.json.

Uso:
  python publicar.py --quem-sou-eu     testa o token e mostra a conta conectada
  python publicar.py --dry-run         mostra o que seria publicado agora, sem publicar
  python publicar.py                   publica o que estiver vencido e ainda não publicado
  python publicar.py --id 2027-01-02-post1   força um item específico (para testes)
"""
import argparse, json, os, sys, time, urllib.error, urllib.parse, urllib.request
from datetime import datetime, timezone

HOST = os.environ.get("GRAPH_HOST", "https://graph.facebook.com").rstrip("/")  # Instagram API com Unified Login
VERSAO = os.environ.get("GRAPH_VERSION", "v27.0")
MAX_POR_EXECUCAO = int(os.environ.get("MAX_POR_EXECUCAO", "4"))
PUBLICAR_INTERATIVOS = os.environ.get("PUBLICAR_STORIES_INTERATIVOS", "false").lower() == "true"
AQUI = os.path.dirname(os.path.abspath(__file__))


def api(metodo, caminho, params, token):
    url = f"{HOST}/{VERSAO}/{caminho}"
    dados = None
    if metodo == "GET":
        url += "?" + urllib.parse.urlencode(params)
    else:
        dados = urllib.parse.urlencode(params).encode()
    req = urllib.request.Request(url, data=dados, method=metodo, headers={"Authorization": f"Bearer {token}"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"HTTP {e.code}: {e.read().decode(errors='replace')}")


def url_da_imagem(caminho):
    base = os.environ.get("IMAGE_BASE_URL")
    if not base:
        repo = os.environ.get("GITHUB_REPOSITORY")
        if not repo:
            sys.exit("Defina IMAGE_BASE_URL (endereço público onde a pasta media/ está hospedada).")
        ramo = os.environ.get('GITHUB_REF_NAME', 'main')
        # o endereço raw do GitHub entrega MP4 como arquivo genérico; o jsDelivr entrega como video/mp4
        if caminho.endswith('.mp4'):
            base = f"https://cdn.jsdelivr.net/gh/{repo}@{ramo}/"
        else:
            base = f"https://raw.githubusercontent.com/{repo}/{ramo}/"
    return base.rstrip("/") + "/" + urllib.parse.quote(caminho)


def publicar(item, ig_id, token):
    video = item.get("video")
    if video:
        params = {"video_url": url_da_imagem(video)}
    else:
        params = {"image_url": url_da_imagem(item["imagem"])}
    if item["tipo"] == "story":
        params["media_type"] = "STORIES"
    else:
        params["caption"] = item["legenda"]
        if video:  # vídeo no feed é publicado como Reel
            params["media_type"] = "REELS"
            params["share_to_feed"] = "true"
    container = api("POST", f"{ig_id}/media", params, token)["id"]
    for _ in range(60 if video else 30):  # espera o processamento (imagem ~60 s, vídeo ~5 min)
        status = api("GET", container, {"fields": "status_code"}, token).get("status_code")
        if status == "FINISHED":
            break
        if status in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"Container com status {status}")
        time.sleep(5 if video else 2)
    else:
        raise RuntimeError("Tempo esgotado esperando o container ficar pronto")
    return api("POST", f"{ig_id}/media_publish", {"creation_id": container}, token)["id"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--quem-sou-eu", action="store_true")
    ap.add_argument("--id")
    ap.add_argument("--agora", help="simula a data/hora atual (ISO, ex: 2027-01-02T12:05:00-03:00)")
    a = ap.parse_args()

    token, ig_id = os.environ.get("IG_ACCESS_TOKEN", ""), os.environ.get("IG_USER_ID", "")
    if a.quem_sou_eu:
        # O token do Unified Login é de um usuário do sistema: as contas vêm por este caminho, não por /me.
        contas = api("GET", "me/assigned_instagram_accounts", {"fields": "id,username"}, token).get("data", [])
        if not contas:
            sys.exit("O token funciona, mas não há conta do Instagram ligada a ele. Gere o token de novo escolhendo a conta.")
        for c in contas:
            print(f'Conta: {c.get("username")}   IG_USER_ID: {c["id"]}')
        return
    if not a.dry_run and not (token and ig_id):
        sys.exit("Defina IG_ACCESS_TOKEN e IG_USER_ID.")

    agenda = json.load(open(os.path.join(AQUI, "agenda.json"), encoding="utf-8"))
    arq_estado = os.path.join(AQUI, "estado.json")
    estado = json.load(open(arq_estado, encoding="utf-8")) if os.path.exists(arq_estado) else {}
    agora = datetime.fromisoformat(a.agora) if a.agora else datetime.now(timezone.utc)

    def salvar():
        if not a.dry_run:
            json.dump(estado, open(arq_estado, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    if a.id:
        fila = [i for i in agenda if i["id"] == a.id]
    else:
        fila = []
        for i in sorted(agenda, key=lambda x: x["quando"]):
            if i["id"] in estado and estado[i["id"]].get("status") != "pendente":
                continue
            horario = datetime.fromisoformat(i["quando"])
            if horario > agora:
                continue
            idade_h = (agora - horario).total_seconds() / 3600
            if i["tipo"] == "story" and idade_h > 20:
                estado[i["id"]] = {"status": "expirado"}; continue
            if i["tipo"] == "post" and idade_h > 12:
                estado[i["id"]] = {"status": "perdido"}; continue
            if i.get("interativo") and not PUBLICAR_INTERATIVOS:
                estado[i["id"]] = {"status": "manual"}; continue
            fila.append(i)
    salvar()

    if not fila:
        print("Nada para publicar agora.")
        return
    for item in fila[:MAX_POR_EXECUCAO]:
        rotulo = f'{item["id"]} ({item["tipo"]}, previsto {item["quando"]})'
        if a.dry_run:
            print("[dry-run] publicaria:", rotulo, "->", url_da_imagem(item.get("video") or item["imagem"]) if os.environ.get("IMAGE_BASE_URL") or os.environ.get("GITHUB_REPOSITORY") else item.get("video") or item["imagem"])
            continue
        tentativas = estado.get(item["id"], {}).get("tentativas", 0) + 1
        try:
            media_id = publicar(item, ig_id, token)
            estado[item["id"]] = {"status": "publicado", "media_id": media_id, "em": datetime.now(timezone.utc).isoformat()}
            print("Publicado:", rotulo)
        except Exception as e:
            falhou = tentativas >= 3
            estado[item["id"]] = {"status": "falhou" if falhou else "pendente", "tentativas": tentativas, "erro": str(e)[:500]}
            print("ERRO em", rotulo, "->", e, file=sys.stderr)
        salvar()


if __name__ == "__main__":
    main()

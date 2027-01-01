#!/usr/bin/env python3
"""Renova o token de longa duração (vale 60 dias). Rode a cada ~50 dias e atualize o secret IG_ACCESS_TOKEN.
Uso: IG_ACCESS_TOKEN=... python renovar_token.py"""
import json, os, urllib.parse, urllib.request
t = os.environ["IG_ACCESS_TOKEN"]
url = "https://graph.instagram.com/refresh_access_token?" + urllib.parse.urlencode({"grant_type": "ig_refresh_token", "access_token": t})
r = json.load(urllib.request.urlopen(url, timeout=60))
print("Novo token:", r["access_token"])
print("Vale por (dias):", round(r["expires_in"] / 86400))

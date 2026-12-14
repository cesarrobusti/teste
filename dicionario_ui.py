# ============================================================
# DICIONÁRIO DE TAGS — componente visual com busca em tempo real
#
# O st.text_input do Streamlit só envia o texto ao pressionar Enter,
# então a busca "enquanto digita" é feita no navegador (JavaScript),
# dentro de um pequeno bloco HTML. Os dados vêm de tags_impacto.py
# (única fonte das tags e definições); nada é escrito aqui.
#
# O bloco é isolado (iframe) e recebe somente texto fixo do projeto,
# nunca conteúdo digitado pelo usuário no app.
# ============================================================

import json

import streamlit as st

import tags_impacto

ALTURA_PX = 440

_PALETAS = {
    "light": {"bg": "#ffffff", "txt": "#1f2430", "mut": "#6b7280", "borda": "#e5e7eb",
              "card": "#f8f9fb", "dest": "#fde68a", "acento": "#2563eb"},
    "dark": {"bg": "#0e1117", "txt": "#e6e8ee", "mut": "#9aa3b2", "borda": "#2b303b",
             "card": "#161a23", "dest": "#7a5d00", "acento": "#6ea8fe"},
}

_MODELO = """<!doctype html><html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
:root{--bg:__bg__;--txt:__txt__;--mut:__mut__;--borda:__borda__;--card:__card__;--dest:__dest__;--ac:__acento__}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--txt);font-family:"Source Sans Pro",system-ui,-apple-system,Segoe UI,Roboto,sans-serif;font-size:15px}
.topo{position:sticky;top:0;background:var(--bg);padding:2px 2px 10px;z-index:2}
.busca{width:100%;padding:10px 12px;font-size:16px;border:1px solid var(--borda);border-radius:10px;background:var(--card);color:var(--txt);outline:none}
.busca:focus{border-color:var(--ac);box-shadow:0 0 0 2px color-mix(in srgb,var(--ac) 25%,transparent)}
.cont{font-size:13px;color:var(--mut);margin:6px 2px 0}
.bloco{margin:14px 2px 8px;font-size:12px;font-weight:700;letter-spacing:.06em;text-transform:uppercase;color:var(--ac)}
.card{border:1px solid var(--borda);background:var(--card);border-radius:10px;padding:10px 12px;margin:0 0 8px}
.nome{font-weight:700;margin-bottom:3px}
.def{color:var(--mut);line-height:1.45;font-size:14px}
mark{background:var(--dest);color:inherit;border-radius:3px;padding:0 1px}
.vazio{color:var(--mut);padding:18px 4px}
</style></head><body>
<div class="topo">
<input id="q" class="busca" type="search" autocomplete="off" placeholder="Buscar por nome ou por palavra da definição…" aria-label="Buscar tag">
<div id="n" class="cont"></div></div>
<div id="lista"></div>
<script>
const DADOS=__DADOS__;
const sa=s=>s.normalize("NFD").replace(/[\\u0300-\\u036f]/g,"").toLowerCase();
const esc=s=>s.replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
function destacar(txt,termo){
  if(!termo)return esc(txt);
  const a=sa(txt),t=sa(termo);let r="",i=0,j;
  if(a.length!==txt.length)return esc(txt);
  while((j=a.indexOf(t,i))>=0){r+=esc(txt.slice(i,j))+"<mark>"+esc(txt.slice(j,j+t.length))+"</mark>";i=j+t.length}
  return r+esc(txt.slice(i));
}
function desenhar(){
  const termo=document.getElementById("q").value.trim(),t=sa(termo);
  let html="",bl=null,total=0;
  for(const [b,nome,def] of DADOS){
    if(t&&!(sa(nome).includes(t)||sa(def).includes(t)))continue;
    if(b!==bl){html+='<div class="bloco">'+esc(b)+'</div>';bl=b}
    html+='<div class="card"><div class="nome">'+destacar(nome,termo)+'</div><div class="def">'+destacar(def,termo)+'</div></div>';
    total++;
  }
  document.getElementById("lista").innerHTML=html||'<div class="vazio">Nenhuma tag encontrada para essa busca.</div>';
  document.getElementById("n").textContent=total+(total===1?" tag":" tags")+(t?" encontrada(s)":" no dicionário");
}
document.getElementById("q").addEventListener("input",desenhar);
desenhar();
</script></body></html>"""


def _tema_atual():
    try:
        return "dark" if st.context.theme.type == "dark" else "light"
    except Exception:
        return "light"


def montar_html(tema="light"):
    itens = [list(i) for i in tags_impacto.listar_tags_com_definicao()]
    dados = json.dumps(itens, ensure_ascii=False).replace("</", "<\\/")
    html = _MODELO.replace("__DADOS__", dados)
    for k, v in _PALETAS[tema].items():
        html = html.replace(f"__{k}__", v)
    return html


def mostrar_dicionario():
    html = montar_html(_tema_atual())
    if hasattr(st, "iframe"):  # versões novas do Streamlit
        st.iframe(html, height=ALTURA_PX)
    else:
        import streamlit.components.v1 as components
        components.html(html, height=ALTURA_PX, scrolling=True)

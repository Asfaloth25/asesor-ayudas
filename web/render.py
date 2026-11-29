"""HTML pieces of the page, following docs/mockup/project/Main.dc.html. Owner: W7.

Pure functions returning HTML strings, so they are unit-tested without Streamlit. Every piece
of text that comes from a backend goes through `esc`, and every link through `safe_url`.
"""

from __future__ import annotations

import re
from html import escape
from urllib.parse import urlparse

from asesor.contracts import Fact, FactSheet, Jurisdiction, ReportGrant, ReportMark

SECTIONS = {
    "puedes": ("✓", "Puedes solicitar", "cumples todos los requisitos", "#1E7A46"),
    "podrias": ("?", "Podrías tener derecho", "faltan datos para decidir", "#3B5B8C"),
    "casi": ("!", "Casi", "falla un solo requisito y se puede cambiar", "#B45309"),
}
MARK_CLASS = {"yes": ("aa-yes", "✓"), "no": ("aa-no", "✗"), "unknown": ("aa-unk", "?")}


def esc(text: object) -> str:
    return escape(str(text or ""), quote=True)


def safe_url(url: str | None) -> str | None:
    if not url:
        return None
    p = urlparse(url)
    return url if p.scheme in ("http", "https") and p.netloc else None


def link(url: str | None, text: str) -> str:
    u = safe_url(url)
    return f'<a href="{esc(u)}" target="_blank" rel="noopener">{esc(text)}</a>' if u else esc(text)


def cite(citation: str, sources: dict[str, str]) -> tuple[str, str | None]:
    """A citation id -> (readable label, URL).

    Card citations (`boe-imv-art-11`) come from sources.yaml. RAG fragments come as
    `<grant>|<document>:<section>:<n>`; `sources` also holds `doc:<document>` -> "BOE-ID|title"
    (data/corpus/corpus.yaml), which gives «Ley 19/2021, art. 10» and the BOE link.
    """
    if "|" not in citation:
        return citation, sources.get(citation)
    doc, _, rest = citation.split("|", 1)[1].partition(":")
    section = rest.split(":", 1)[0]
    boe, _, title = sources.get(f"doc:{doc}", "").partition("|")
    short = (title.split(",")[0].split(" (")[0].strip() or doc) if title else doc
    art = re.match(r"Art[íi]culo\s*(\w+)", section)
    if art:
        label = f"{short}, art. {art.group(1)}"
    elif section:
        words = re.sub(r"(?<=[a-z])(?=[A-Z0-9])", " ", section)  # "AnexoI" -> "Anexo I"
        label = f"{short}, {words[:1].lower()}{words[1:]}"
    else:
        label = short
    url = f"https://www.boe.es/buscar/act.php?id={boe}" + (f"#a{art.group(1)}" if art else "") if boe else None
    return label, url


CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Public+Sans:wght@400;500;600;700&display=swap');
:root{--aa-navy:#1F3A63;--aa-ink:#1B2430;--aa-muted:#556070;--aa-body:#3A4555;--aa-line:#DDE2E9;
  --aa-bg:#F5F6F8;--aa-soft:#EEF2F8;--aa-green:#1E7A46;--aa-green-bg:#E7F3EC;--aa-green-ink:#155C35;
  --aa-amber:#B45309;--aa-red-bg:#FCE8E6;--aa-red-ink:#8A1C12}
html, body, .stApp, .stApp p, .stApp button, .stApp input, .stApp textarea, .stApp label{
  font-family:'Public Sans',system-ui,sans-serif !important}
.stApp{background:var(--aa-bg);color:var(--aa-ink)}
header[data-testid="stHeader"], #MainMenu, footer, [data-testid="stToolbar"]{display:none !important}
.block-container{max-width:1240px !important;padding-top:0 !important;padding-bottom:0 !important}
.stApp a{color:var(--aa-navy)} .stApp a:hover{color:#122640}
.aa-bleed{margin-left:calc(50% - 50vw);margin-right:calc(50% - 50vw)}
.aa-wrap{max-width:1240px;margin:0 auto;padding:0 32px}
.aa-header{background:#fff;border-bottom:1px solid var(--aa-line)}
.aa-header .aa-wrap{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:16px;padding:16px 32px}
.aa-logo{display:flex;align-items:center;gap:12px}
.aa-logo b{width:36px;height:36px;border-radius:8px;background:var(--aa-navy);color:#fff;display:flex;
  align-items:center;justify-content:center;font-size:15px}
.aa-logo span{display:flex;flex-direction:column;font-weight:700;font-size:17px}
.aa-logo small{font-weight:400;font-size:13px;color:var(--aa-muted)}
.aa-nav{display:flex;flex-wrap:wrap;gap:24px;font-size:15px;font-weight:500}
.aa-nav a{text-decoration:none}
.aa-pill{display:flex;align-items:center;gap:8px;padding:6px 12px;border-radius:999px;font-size:13px;font-weight:600}
.aa-pill i{width:8px;height:8px;border-radius:50%}
.aa-pill.ok{background:var(--aa-green-bg);color:var(--aa-green-ink)} .aa-pill.ok i{background:var(--aa-green)}
.aa-pill.down{background:#F1E3D3;color:#7A3A05} .aa-pill.down i{background:var(--aa-amber)}
.aa-hero{background:var(--aa-navy);color:#fff}
.aa-hero .aa-wrap{display:flex;flex-wrap:wrap;gap:48px;align-items:center;padding:64px 32px 72px}
.aa-hero-text{flex:999 1 520px;display:flex;flex-direction:column;gap:20px}
.aa-kicker{font-size:14px;font-weight:600;letter-spacing:.06em;text-transform:uppercase;color:#B9C8DE}
.aa-hero h1{margin:0;font-size:46px;line-height:1.12;font-weight:700;color:#fff;padding:0}
.aa-hero p{margin:0;font-size:19px;line-height:1.55;color:#DCE4EF;max-width:640px}
.aa-cta{display:flex;flex-wrap:wrap;gap:12px;margin-top:8px}
.aa-cta a{text-decoration:none;padding:14px 24px;border-radius:8px;font-weight:700;font-size:16px}
.aa-cta a.primary{background:#fff;color:var(--aa-navy)} .aa-cta a.ghost{border:1px solid #8FA5C4;color:#fff}
.aa-translate{flex:1 1 360px;background:#fff;color:var(--aa-ink);border-radius:12px;padding:24px;
  display:flex;flex-direction:column;gap:14px}
.aa-translate span{font-size:13px;font-weight:600;color:var(--aa-muted)}
.aa-translate p{margin:0;font-size:16px;color:var(--aa-ink)} .aa-translate hr{border:0;height:1px;background:var(--aa-line);margin:0}
.aa-h2{margin:56px 0 24px;font-size:32px;font-weight:700;color:var(--aa-ink)}
.aa-lead{margin:-16px 0 20px;font-size:16px;color:var(--aa-body)}
.aa-cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:24px}
.aa-card{background:#fff;border:1px solid var(--aa-line);border-radius:12px;padding:24px;display:flex;flex-direction:column;gap:8px}
.aa-card h3{margin:0;font-size:19px;padding:0;color:var(--aa-ink)} .aa-card p{margin:0;font-size:16px;line-height:1.55;color:var(--aa-body)}
.aa-label{font-size:13px;font-weight:700;color:var(--aa-muted);letter-spacing:.04em;text-transform:uppercase}
.aa-chatbar{display:flex;align-items:center;gap:8px;font-size:14px;color:var(--aa-body)}
.aa-chatbar i{width:8px;height:8px;border-radius:50%;background:var(--aa-green)}
.aa-chatbar i.auto{background:var(--aa-amber)} .aa-chatbar i.off{background:#8C97A6}
.aa-chat{display:flex;flex-direction:column-reverse;overflow-y:auto;max-height:470px;min-height:300px}
.aa-chat-inner{display:flex;flex-direction:column;gap:14px;padding:4px 2px}
.aa-msg{max-width:82%;padding:12px 16px;font-size:15px;line-height:1.5;white-space:pre-wrap}
.aa-msg.assistant{align-self:flex-start;background:var(--aa-soft);border-radius:4px 12px 12px 12px}
.aa-msg.citizen{align-self:flex-end;background:var(--aa-navy);color:#fff;border-radius:12px 4px 12px 12px}
.aa-typing{align-self:flex-start;font-size:14px;color:var(--aa-muted);font-style:italic}
.aa-error{align-self:stretch;background:var(--aa-red-bg);color:var(--aa-red-ink);border-radius:8px;padding:10px 14px;font-size:14px}
.aa-fact{display:flex;justify-content:space-between;gap:8px;padding:10px 12px;border:1px solid var(--aa-line);
  border-radius:8px;font-size:14px;background:#fff}
.aa-fact.edited{border-color:#8FA5C4;background:var(--aa-soft)}
.aa-fact small{color:var(--aa-muted)}
.aa-muted{font-size:13px;color:var(--aa-muted);margin:0}
.aa-maint{background:#FFF7ED;border:1px solid #F1D3B0;color:#7A3A05;border-radius:12px;padding:16px 20px;font-size:15px}
.aa-result-head{display:flex;flex-wrap:wrap;justify-content:space-between;gap:12px;align-items:baseline;margin:8px 0 4px}
.aa-result-head h3{margin:0;font-size:24px;padding:0}
.aa-sec{display:flex;align-items:center;gap:10px;margin:18px 0 10px}
.aa-sec b{width:28px;height:28px;border-radius:50%;color:#fff;display:flex;align-items:center;justify-content:center}
.aa-sec h4{margin:0;font-size:19px;padding:0;color:var(--aa-ink)} .aa-sec span{font-size:14px;color:var(--aa-muted)}
.aa-grant{border:1px solid var(--aa-line);border-radius:10px;padding:16px 18px;display:flex;flex-direction:column;gap:10px;background:#fff}
.aa-grant-head{display:flex;flex-wrap:wrap;justify-content:space-between;gap:8px}
.aa-grant-name{font-weight:700;font-size:17px}
.aa-badge{font-size:12px;font-weight:600;padding:4px 10px;border-radius:999px;background:var(--aa-soft);color:var(--aa-navy);text-transform:uppercase}
.aa-badge.closed{background:#F1E3D3;color:#7A3A05}
.aa-chips{display:flex;flex-wrap:wrap;gap:8px;font-size:14px}
.aa-chip{padding:6px 10px;border-radius:6px}
.aa-yes{background:var(--aa-green-bg);color:var(--aa-green-ink)}
.aa-no{background:var(--aa-red-bg);color:var(--aa-red-ink);font-weight:600}
.aa-unk{background:var(--aa-soft);color:#24406B;border:1px dashed #3B5B8C}
.aa-note{font-size:14px} .aa-change{font-size:14px;font-weight:600;color:#8A3F06}
.aa-window{font-size:14px;color:var(--aa-muted)}
.aa-req{background:var(--aa-bg);border-radius:8px;padding:14px 16px;display:flex;flex-direction:column;gap:6px;
  font-size:14px;line-height:1.5;margin-bottom:10px}
.aa-req em{font-style:normal;color:var(--aa-muted)}
.aa-steps{display:flex;flex-wrap:wrap;gap:12px}
.aa-step{flex:1 1 180px;background:#fff;border:1px solid var(--aa-line);border-radius:12px;padding:18px;display:flex;flex-direction:column;gap:6px}
.aa-step.par{background:var(--aa-soft);border-color:#8FA5C4}
.aa-step small{font-size:12px;font-weight:700;color:var(--aa-muted)} .aa-step b{font-weight:700}
.aa-step span{font-size:14px;color:var(--aa-body);line-height:1.5}
.aa-arch{margin-top:16px;background:#fff;border:1px solid var(--aa-line);border-radius:12px;padding:20px;
  display:flex;flex-wrap:wrap;align-items:center;justify-content:center;gap:10px;font-size:14px}
.aa-arch div{border:1px solid #8FA5C4;border-radius:8px;padding:10px 14px;text-align:center;background:var(--aa-soft)}
.aa-arch div small{display:block;color:var(--aa-muted);font-size:12px}
.aa-arch span{color:var(--aa-muted);font-weight:700}
@media (max-width:640px){
  .aa-wrap, .aa-header .aa-wrap{padding-left:20px;padding-right:20px}
  .aa-hero .aa-wrap{padding:36px 20px 44px;gap:28px}
  .aa-hero h1{font-size:31px} .aa-hero p{font-size:17px}
  .aa-nav{gap:14px;font-size:14px}
  .aa-h2{font-size:26px;margin:40px 0 18px}
  .aa-sec{flex-wrap:wrap} .aa-sec span{flex-basis:100%;padding-left:38px;margin-top:-6px}
}
.aa-list{margin:4px 0 0;padding-left:20px;font-size:15px;line-height:1.55;color:var(--aa-body)}
.aa-list li{margin:4px 0}
.aa-footer{margin-top:56px;background:var(--aa-ink);color:#C9D1DC}
.aa-footer .aa-wrap{display:flex;flex-wrap:wrap;justify-content:space-between;gap:16px;font-size:14px;padding:32px}
/* Streamlit widgets in the mockup's palette */
div[data-testid="stVerticalBlockBorderWrapper"]{background:#fff;border-color:var(--aa-line) !important;border-radius:12px !important}
.stButton button{border-radius:8px;font-weight:600}
.stButton button[kind="secondary"], [data-testid="stPopover"] button, [data-testid="stExpander"] summary,
[data-testid="stBaseButton-secondary"]{background:#fff !important;color:var(--aa-ink) !important;border:1px solid var(--aa-line) !important}
.stButton button[kind="secondary"] p, [data-testid="stPopover"] button p, [data-testid="stExpander"] summary p{color:var(--aa-ink) !important}
.stButton button[kind="secondary"]:hover{border-color:var(--aa-navy) !important;color:var(--aa-navy) !important}
.stButton button[kind="secondary"]:disabled{background:#F5F6F8 !important;color:#8C97A6 !important}
.stButton button[kind="secondary"]:disabled p{color:#8C97A6 !important}
.stApp input, .stApp textarea, [data-testid="stChatInput"] textarea{background:#fff !important;color:var(--aa-ink) !important}
[data-testid="stExpander"] details{background:#fff;border-color:var(--aa-line) !important}
.stApp [data-testid="stMarkdownContainer"] table{font-size:14px;border-collapse:collapse;color:var(--aa-ink)}
.stApp [data-testid="stMarkdownContainer"] th{background:var(--aa-soft);color:var(--aa-navy);font-weight:600}
.stApp [data-testid="stMarkdownContainer"] th, .stApp [data-testid="stMarkdownContainer"] td{border:1px solid var(--aa-line);padding:6px 10px}
.stButton button[kind="primary"]{background:var(--aa-navy);border-color:var(--aa-navy);color:#fff}
.stButton button[kind="primary"]:disabled{background:#DDE2E9;border-color:#C9D1DC;color:#3A4555}
.stButton button[kind="primary"]:disabled p{color:#3A4555 !important}
.st-key-presets .stButton button{justify-content:flex-start;padding:10px 14px}
.st-key-presets .stButton button > div{justify-content:flex-start;width:100%}
.st-key-presets .stButton button p{text-align:left}
[class*="st-key-pop_"] button{justify-content:flex-start;font-weight:400;text-align:left}
[class*="st-key-pop_"] button > div{justify-content:flex-start;width:100%}
[class*="st-key-pop_"] button p{text-align:left;white-space:normal}
.st-key-options .stButton button{border-radius:999px;font-weight:500;padding:4px 14px;min-height:0}
</style>
"""


def header(available: bool, demo: bool = False) -> str:
    if not available:
        pill = '<div class="aa-pill down"><i></i>En mantenimiento</div>'
    elif demo:
        pill = '<div class="aa-pill down"><i></i>Demo con respuestas simuladas</div>'
    else:
        pill = '<div class="aa-pill ok"><i></i>Asistente disponible</div>'
    return f"""<div class="aa-bleed aa-header"><div class="aa-wrap">
<div class="aa-logo"><b>AA</b><span>Asesor de ayudas<small>Madrid · Estatal, Comunidad y Ayuntamiento</small></span></div>
<nav class="aa-nav"><a href="#problema">El problema</a><a href="#como">Cómo funciona</a>
<a href="#pruebalo">Pruébalo</a><a href="#resultados">Resultados</a><a href="#datos">Tus datos</a></nav>{pill}</div></div>"""


HERO = """<div class="aa-bleed aa-hero"><div class="aa-wrap">
<div class="aa-hero-text"><span class="aa-kicker">Orientación sobre ayudas públicas</span>
<h1>Cuéntanos tu situación con tus palabras. Te traducimos la normativa.</h1>
<p>Un asistente que entiende cómo hablas, lee por ti el BOE y las normas de la Comunidad y del
Ayuntamiento de Madrid, y te dice a qué ayudas podrías acceder, qué te falta y qué podrías cambiar.
Cada requisito, explicado y citado.</p>
<div class="aa-cta"><a class="primary" href="#pruebalo">Pruébalo ahora</a><a class="ghost" href="#como">Cómo funciona</a></div></div>
<div class="aa-translate"><span>TÚ DICES</span><p><i>«me echaron en marzo y vivo de alquiler con mis dos críos»</i></p><hr>
<span>LA LEY DICE</span><p style="color:#3A4555;font-size:15px">situación legal de desempleo · unidad de convivencia · arrendatario de vivienda habitual</p><hr>
<span>TE EXPLICAMOS</span><p style="font-size:15px">Que te despidieran cuenta como «situación legal de desempleo»: cumples ese requisito del subsidio.</p></div>
</div></div>"""

PROBLEM = """<h2 id="problema" class="aa-h2">El problema</h2><div class="aa-cards">
<div class="aa-card"><h3>Dispersas</h3><p>Cada ayuda vive en una web distinta: BOE, Seguridad Social, SEPE, Comunidad de Madrid, Ayuntamiento.</p></div>
<div class="aa-card"><h3>Ilegibles</h3><p>Los requisitos están en lenguaje jurídico. Quien más las necesita es quien menos puede leerlas.</p></div>
<div class="aa-card"><h3>«Casi» invisibles</h3><p>Muchas veces falla un solo requisito que se puede cambiar, como apuntarse al paro o empadronarse. Nadie te lo dice.</p></div>
</div>"""

HOW = """<h2 id="como" class="aa-h2">Cómo funciona</h2>
<p class="aa-lead">Lo que pasa con una consulta, de tu mensaje al informe. El modelo propone; el código decide la sección.</p>
<div class="aa-steps">
<div class="aa-step"><small>1</small><b>Entrevista</b><span>Apunta lo que cuentas como hechos breves y pregunta de una en una, la que más requisitos resuelve. Máx. 10 preguntas. «No sé» siempre vale.</span></div>
<div class="aa-step"><small>2</small><b>Orquestador</b><span>Se queda con las ayudas que corresponden a tu municipio (estatales, de la Comunidad y del Ayuntamiento).</span></div>
<div class="aa-step par"><small>3 · en paralelo</small><b>Evaluadores × ayuda</b><span>Cada uno ve tus hechos, la ficha de su ayuda con el texto legal literal y los artículos del BOE que encuentra el buscador (RAG) para cada requisito. Marca cada requisito ✓, ✗ o ?, citando el hecho en que se apoya. Sin hecho que lo respalde, ?.</span></div>
<div class="aa-step"><small>4</small><b>Clasificador</b><span>Código, no el modelo: todo ✓ → puedes; algún ? y ningún ✗ → podrías; un solo ✗ cambiable → casi.</span></div>
<div class="aa-step"><small>5</small><b>Informe</b><span>En palabras claras, con el artículo citado y el enlace a la sede de cada ayuda.</span></div>
</div>
<div class="aa-card" style="margin-top:16px"><h3>De dónde sale el texto legal</h3><p>Cada ayuda tiene una
<b>ficha</b>: sus requisitos copiados literalmente de la norma (descargada de la API de datos abiertos del
BOE, con su fecha), una versión en palabras claras y si el requisito se puede cambiar. Cada ficha la
revisa a mano una persona del equipo: las 15 actuales se revisaron contra la norma el 28/11/2026. El evaluador
trabaja sobre esa ficha, no sobre lo que el modelo recuerde de la ley.</p></div>
<div class="aa-arch">
<div>Tu navegador</div><span>→</span>
<div>Esta web<small>Streamlit, fuera de la DGX</small></div><span>→</span>
<div>Túnel ngrok<small>dominio fijo</small></div><span>→</span>
<div>API del asesor<small>DGX · sesión en memoria</small></div><span>→</span>
<div>Qwen3.8-27B-FP8<small>servicio de inferencia de la universidad</small></div>
</div>
<p class="aa-muted" style="text-align:center;margin-top:8px">Cada petición vuelve por el mismo camino.</p>
<div class="aa-card" style="margin-top:16px"><h3>Limitaciones</h3><ul class="aa-list">
<li>Es orientación: la decisión es del organismo que gestiona cada ayuda.</li>
<li>Los umbrales (IPREM, salario mínimo…) cambian cada año: cada ficha lleva la fecha de su texto legal.</li>
<li>Si un evaluador falla o responde mal, sus requisitos quedan en «?», nunca en ✓.</li>
<li>La conversación vive en la memoria del servidor: si se reinicia, se pierde y hay que empezar de nuevo.</li>
<li>Si el servidor de la DGX o el túnel se caen, la página pasa a «En mantenimiento».</li>
<li>Solo en castellano y solo para Madrid.</li>
</ul></div>"""

PRIVACY = """<h2 id="datos" class="aa-h2">Tus datos</h2><div class="aa-card"><ul class="aa-list">
<li>No hace falta que digas tu nombre, tu DNI ni tu dirección: basta con contar tu situación.</li>
<li>La conversación no se guarda en ninguna base de datos: vive en la memoria del servidor y se borra
tras 30 minutos sin actividad.</li>
<li>No se usa para entrenar ningún modelo. Para evaluar el sistema usamos solo perfiles inventados.</li>
<li>Tus mensajes pasan por esta web, por un túnel de un tercero (ngrok) y llegan al servidor de la
universidad donde funciona el modelo. No se envían a empresas de inteligencia artificial.</li>
</ul></div>"""

FOOTER = """<div class="aa-bleed aa-footer"><div class="aa-wrap">
<span>Herramienta de orientación. No es un organismo oficial ni emite resoluciones.</span>
<span>Javier Escobar · Javier Ahumada · Marcos Garrido — Modelos Generativos Profundos · MIA · ICAI · 2026</span>
</div></div>"""

METHOD = """<div class="aa-card"><h3>Cómo lo medimos</h3><ul class="aa-list">
<li><b>Casos:</b> 30 perfiles inventados de Madrid, de 10 tipos (madre sola, parado mayor de 52, joven de
alquiler…), escritos en registro coloquial, de baja alfabetización y de español no nativo. Los genera
código con una semilla fija, con valores cerca de los umbrales de cada ayuda; no los escribe el modelo.</li>
<li><b>Respuesta correcta:</b> la calcula código a partir de los requisitos de cada ficha y del perfil
oculto, nunca el modelo.</li>
<li><b>Conversación:</b> otro modelo hace de ciudadano: responde desde el perfil oculto y dice «No sé»
a lo que esa persona no sabría.</li>
<li><b>Comparación:</b> multi-agente frente a agente único, con 0, 5 y 10 preguntas.</li>
<li><b>Métricas:</b> acierto por ayuda (sección) y por requisito (✓ ✗ ?), falsos «Puedes solicitar»
(el error que más daño hace), ayudas «Casi» encontradas, y coste: preguntas, llamadas al modelo,
tokens y segundos por consulta.</li>
</ul>"""

RESULTS_PENDING = METHOD + """<p class="aa-muted" style="margin-top:8px">Los números aparecerán aquí cuando termine la evaluación.</p></div>"""

MAINTENANCE = """<div class="aa-maint"><b>En mantenimiento.</b> Ahora mismo no hay ningún asesor encendido.
El asistente se enciende para las demostraciones; mientras tanto puedes leer cómo funciona y ver los resultados.</div>"""

DEMO_STUB = """<div class="aa-maint"><b>Demo con respuestas simuladas.</b> Este asesor funciona sin modelo
de lenguaje: hace dos preguntas fijas y no evalúa de verdad (todo sale como «falta dato»). Sirve para
probar la página; el asesor real se enciende en la DGX.</div>"""

DEMO = """<div class="aa-maint"><b>Demo con respuestas simuladas.</b> El asesor real no está encendido ahora.
Esta demo reproduce una entrevista de ejemplo con el texto legal real de tres ayudas estatales; las
respuestas del asesor están escritas de antemano. Pulsa el perfil para verla, y luego cambia o quita
datos en «Lo que has contado» y vuelve a evaluar.</div>"""


def catalog(health: dict) -> str:
    """«N ayudas · normativa a DD/MM/AAAA» if the backend's /health says so (optional field)."""
    c = health.get("catalog")
    if not isinstance(c, dict) or not c.get("grants"):
        return ""
    as_of = str(c.get("as_of") or "")
    if len(as_of) == 10 and as_of[4] == "-":
        as_of = f"{as_of[8:10]}/{as_of[5:7]}/{as_of[:4]}"
    date = f" · texto legal a {esc(as_of)}" if as_of else ""
    return f'<p class="aa-muted">{int(c["grants"])} ayudas en el catálogo{date}</p>'


# -- chat ------------------------------------------------------------------------------


def chat(messages: list[dict], typing: bool = False, error: str | None = None) -> str:
    body = "".join(
        f'<div class="aa-msg {"citizen" if m["role"] == "citizen" else "assistant"}">{esc(m["text"])}</div>'
        for m in messages
    )
    if error:
        body += f'<div class="aa-error">{esc(error)}</div>'
    if typing:
        body += '<div class="aa-typing">El asesor está pensando…</div>'
    return f'<div class="aa-chat"><div class="aa-chat-inner">{body}</div></div>'


def chat_bar(
    mode: str, preset: str | None, asked: int, budget: int, available: bool, done: bool = False
) -> str:
    if not available:
        return '<div class="aa-chatbar"><i class="off"></i>Asesor no disponible</div>'
    who = f"Entrevista automática · perfil «{esc(preset)}»" if mode == "auto" and preset else "Entrevista"
    if done:
        n = f" en {asked} pregunta{'s' if asked != 1 else ''}" if asked else ""
        return f'<div class="aa-chatbar"><i></i>Entrevista completada{n}</div>'
    count = f" · pregunta {asked} de {budget}" if asked else ""
    return f'<div class="aa-chatbar"><i class="{"auto" if mode == "auto" else ""}"></i>{who}{count}</div>'


FACTS_HEAD = (
    '<span class="aa-label">Lo que has contado</span>'
    '<p class="aa-muted">Puedes corregir o añadir cualquier dato.</p>'
)


def fact(f: Fact) -> str:
    edited = " edited" if f.origin == "edited" else ""
    return f'<div class="aa-fact{edited}"><span>{esc(f.text)}</span></div>'


def fact_label(f: Fact) -> str:
    """Widget label for a fact: plain text (Streamlit labels parse Markdown, so it is escaped)."""
    text = f.text.replace("\\", "\\\\")
    for ch in "*_`[]#<>|~$":
        text = text.replace(ch, "\\" + ch)
    return f"{text} · editado" if f.origin == "edited" else text


def facts_static(sheet: FactSheet) -> str:
    """Fact list without widgets, shown while a stream is running."""
    if not sheet.facts:
        return '<p class="aa-muted">Todavía no has contado nada.</p>'
    items = "".join(fact(f) for f in sheet.facts)
    muni = f'<p class="aa-muted">Municipio: {esc(sheet.municipality)}</p>' if sheet.municipality else ""
    return f'<div style="display:flex;flex-direction:column;gap:8px">{muni}{items}</div>'


# -- report ----------------------------------------------------------------------------


def jurisdiction_badge(j: Jurisdiction) -> str:
    if j.level == "estatal":
        return "Estatal"
    if j.level == "ccaa":
        return j.region or "Comunidad autónoma"
    return f"Ayuntamiento de {j.city}" if j.city else "Ayuntamiento"


def section_header(section: str) -> str:
    icon, title, sub, color = SECTIONS[section]
    return f'<div class="aa-sec"><b style="background:{color}">{icon}</b><h4>{title}</h4><span>{sub}</span></div>'


def chip(m: ReportMark) -> str:
    cls, icon = MARK_CLASS[m.mark]
    return f'<span class="aa-chip {cls}" title="{esc(m.explanation)}">{icon} {esc(m.plain_text)}</span>'


def grant_card(g: ReportGrant, sources: dict[str, str] | None = None) -> str:
    sources = sources or {}
    badge_cls = "aa-badge closed" if g.window == "closed" else "aa-badge"
    badge = esc(jurisdiction_badge(g.jurisdiction))
    if g.window == "closed":
        badge = f"Plazo cerrado · {badge}"
    parts = [
        f'<div class="aa-grant-head"><span class="aa-grant-name">{esc(g.name)}</span>'
        f'<span class="{badge_cls}">{badge}</span></div>'
    ]
    if g.window == "closed":
        parts.append(
            '<span class="aa-window">El plazo de solicitud está cerrado ahora mismo. '
            "Te lo enseñamos para que puedas prepararte para la próxima convocatoria.</span>"
        )
    elif g.window == "open":
        parts.append('<span class="aa-window">Convocatoria abierta ahora.</span>')
    parts.append(f'<div class="aa-chips">{"".join(chip(m) for m in g.marks)}</div>')

    missing = [m.plain_text for m in g.marks if m.mark == "unknown"]
    if g.section == "podrias" and missing:
        parts.append(
            '<span class="aa-note">Falta saber: <strong>'
            + esc("; ".join(missing))
            + "</strong>. Si lo sabes, añádelo en «Lo que has contado» y vuelve a evaluar.</span>"
        )
    if g.section == "casi":
        for m in g.marks:
            if m.mark == "no" and m.how_to_change:
                parts.append(f'<span class="aa-change">Cómo cambiarlo: {esc(m.how_to_change)}</span>')

    shown: dict[str, str | None] = {}  # one link per article, however many fragments cite it
    for c in sorted({m.citation for m in g.marks if m.citation}):
        label, url = cite(c, sources)
        shown.setdefault(label, url)
    src = " · ".join(link(url, label) for label, url in shown.items())
    parts.append(
        f'<span class="aa-note">Cómo solicitarla: {link(g.official_url, "sede oficial")}'
        + (f" · Fuente: {src}" if src else "")
        + "</span>"
    )
    return f'<div class="aa-grant">{"".join(parts)}</div>'


def requirement_detail(m: ReportMark, sources: dict[str, str] | None = None) -> str:
    sources = sources or {}
    cls, icon = MARK_CLASS[m.mark]
    cite_html = f" — {link(cite(m.citation, sources)[1], cite(m.citation, sources)[0])}" if m.citation else ""
    rows = [
        f'<span><span class="aa-chip {cls}">{icon}</span> <b>{esc(m.plain_text)}</b></span>',
        f"<span><em>Lo que dice la ley:</em> «{esc(m.legal_text)}»{cite_html}</span>",
    ]
    if m.explanation:
        rows.append(f"<span><em>Por qué:</em> {esc(m.explanation)}</span>")
    if m.mark == "no" and m.how_to_change:
        rows.append(f'<span class="aa-change">Cómo cambiarlo: {esc(m.how_to_change)}</span>')
    return f'<div class="aa-req">{"".join(rows)}</div>'


def report_head() -> str:
    return (
        '<div class="aa-result-head"><h3>Tu resultado</h3><span class="aa-muted">Orientativo. '
        "No sustituye a la resolución del organismo que gestiona cada ayuda.</span></div>"
    )


def report_empty() -> str:
    return (
        '<p class="aa-muted">Con lo que nos has contado no encontramos ninguna ayuda que encaje. '
        "Si algún dato no es correcto, corrígelo en «Lo que has contado» y vuelve a evaluar.</p>"
    )

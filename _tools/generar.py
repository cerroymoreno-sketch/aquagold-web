#!/usr/bin/env python3
"""Genera las paginas SEO de aquagold.es a partir de tratamiento-agua-valencia.html.
Dureza: SINAC (Ministerio de Sanidad) via elmapadelagua.com, descargado el 30/12/2026.
Se puede ejecutar varias veces: no duplica enlaces ni entradas del sitemap."""
import json, os, re, urllib.parse as U
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
HOY, B = '2026-12-30', 'https://aquagold.es/'
# municipio, habitantes, dureza en grados franceses, fecha del analisis
V = """València,840792,42,2026-09-11;Torrent,90928,53.4,2026-11-05;Paterna,76019,48,2026-10-29;Sagunt,73031,44,2026-08-07;Alzira,48236,43,2026-06-08;Mislata,47079,48,2026-06-17;Burjassot,41299,46,2026-06-11;Ontinyent,37012,23,2026-10-14;Aldaia,34630,44.1,2026-09-10;Manises,32609,50,2026-06-18;Xirivella,32093,47,2026-09-16;Xàtiva,31008,25.4,2026-10-01;Catarroja,30604,46,2026-06-25;Alaquàs,30166,44,2026-06-17;Sueca,29194,61,2026-11-02;Bétera,28560,46,2026-06-11;Algemesí,28306,56,2026-06-08;Paiporta,28136,46,2026-06-25;La Pobla de Vallbona,27471,50.4,2026-09-10;Quart de Poblet,26967,57,2026-10-29;Oliva,26813,29.6,2026-10-06;Alboraia,26273,45.5,2023-10-16;Llíria,25333,51.7,2026-10-13;Cullera,24702,50.5,2026-03-24;Riba-roja de Túria,24616,60.4,2026-09-24;Picassent,23202,33,2026-11-13;Alfafar,22270,42.3,2026-10-21;Montcada,22213,48,2026-06-30;Carcaixent,21934,22,2026-09-02;Puçol,21659,45,2026-10-23;Requena,20982,34.8,2026-10-22;Silla,20482,45,2026-06-12;L'Eliana,19839,32.3,2026-08-21;Chiva,17951,32,2026-10-26;Tavernes de la Valldigna,17866,25.7,2026-11-03;Massamagrell,17566,46,2026-09-02;Albal,17365,45.3,2023-10-17;Carlet,16857,34,2026-06-17;Benetússer,16734,44,2026-06-10;Alginet,14844,39,2026-06-10;Canals,13746,34,2026-09-21;Godella,13533,49,2026-06-30;Benaguasil,12668,51,2026-06-15;L'Alcúdia,12587,39,2026-06-08;Benifaió,12262,47,2026-10-21;Picanya,11901,46.8,2026-10-28;Utiel,11663,39.8,2026-10-06;Vilamarxant,11403,49,2026-10-19;San Antonio de Benagéber,11192,43.2,2026-08-03;Buñol,9858,41,2026-06-09;El Puig de Santa Maria,9490,47,2026-10-05"""
C = """Castelló de la Plana,183711,45.1,2026-10-19;Vila-real,53623,55.1,2026-06-22;Borriana,37915,56.5,2026-10-14;La Vall d'Uixó,32242,40,2026-11-03;Vinaròs,30529,36,2026-11-12;Benicarló,30296,34.7,2026-09-15;Almassora,29159,43.3,2026-06-08;Onda,26190,57.2,2026-10-28;Benicàssim,20539,52.5,2026-11-11;Nules,14315,14.3,2026-11-11;Orpesa,12640,5.2,2026-11-11;L'Alcora,10664,75.1,2026-11-04;Segorbe,9805,45.6,2026-11-10;Peníscola,8774,44.1,2026-11-03;Moncofa,8339,32.6,2026-06-04;Alcalà de Xivert,7349,33.1,2026-10-20;Almenara,6813,61.4,2026-09-09;Torreblanca,5744,36.7,2026-11-04;Betxí,5659,38,2026-11-03"""
def lee(t, p):
    return [dict(n=a, h=int(b), d=float(c), f=d, p=p) for a, b, c, d in (x.split(',') for x in t.split(';'))]
VA, CS = lee(V, 'Valencia'), lee(C, 'Castellón')
M = {m['n']: m for m in VA + CS}
# pagina -> municipio, nombre buscado, vecinos, nota local propia
CIU = {
 'torrent': ('Torrent', 'Torrent', ['Alaquàs', 'Aldaia', 'Picanya'], 'En Torrent conviven pisos del centro, adosados y urbanizaciones con parcela. En un piso el espacio suele mandar en la elección; en una vivienda con parcela conviene separar el agua de la casa de la del riego, que no necesita tratamiento.'),
 'paterna': ('Paterna', 'Paterna', ['Burjassot', 'Manises', 'Mislata'], 'Paterna reúne el casco urbano, La Cañada y zonas de empresas. En los chalets de La Cañada se instala en la entrada general; en oficinas y naves suele interesar además una fuente de agua conectada a la red.'),
 'sagunto': ('Sagunt', 'Sagunto', ['Puçol', 'Almenara', 'El Puig de Santa Maria'], 'Damos servicio tanto en Sagunto ciudad como en el Puerto de Sagunto. Son núcleos separados, así que dinos en cuál vives para revisar la red que te abastece.'),
 'alzira': ('Alzira', 'Alzira', ['Algemesí', 'Carcaixent', 'Benifaió'], 'En la Ribera los datos cambian mucho en pocos kilómetros: Carcaixent publica una dureza de casi la mitad que Alzira y Algemesí la supera. Por eso no usamos el dato del pueblo de al lado.'),
 'burjassot': ('Burjassot', 'Burjassot', ['Godella', 'Paterna', 'Mislata'], 'En Burjassot predominan los pisos. Antes de recomendar nada comprobamos si hay galería o hueco bajo el fregadero, desagüe cercano y acceso a la llave general de la vivienda.'),
 'riba-roja': ('Riba-roja de Túria', 'Riba-roja de Túria', ['Vilamarxant', "L'Eliana", 'Manises'], "Riba-roja publica una de las durezas más altas del entorno, casi el doble que L'Eliana. En urbanizaciones y chalets se trata el agua de la casa y se deja aparte la de riego y piscina."),
 'lliria': ('Llíria', 'Llíria', ['Benaguasil', 'La Pobla de Vallbona', 'Bétera'], 'En Llíria hay casco urbano y muchas viviendas diseminadas. Si tu casa se abastece de un pozo propio, el dato de la red no sirve y hay que analizar esa agua antes de elegir equipo.'),
 'vila-real': ('Vila-real', 'Vila-real', ['Borriana', 'Almassora', 'Onda'], 'La red de Vila-real se divide en dos zonas de abastecimiento, la general y la de la Ermita, por lo que conviene saber cuál llega a tu calle antes de programar un descalcificador.'),
 'burriana': ('Borriana', 'Burriana', ['Vila-real', 'Nules', 'Almassora'], 'Burriana y Nules son vecinas y sus datos no se parecen: 56,5 frente a 14,3 °fH. En las viviendas de playa que solo se usan en verano también valoramos si compensa la inversión.'),
 'benicassim': ('Benicàssim', 'Benicàssim', ['Castelló de la Plana', 'Orpesa', 'Borriana'], 'En Benicàssim hay muchas segundas residencias. Un equipo que pasa meses parado necesita una pauta de puesta en marcha distinta, y te la dejamos explicada. En la vecina Orpesa el dato publicado es muy bajo, así que allí muchas veces no hace falta descalcificar.'),
 'vinaros': ('Vinaròs', 'Vinaròs', ['Benicarló', 'Peníscola', 'Alcalà de Xivert'], 'En el Baix Maestrat agrupamos las visitas de Vinaròs, Benicarló y Peníscola para poder darte fecha antes. Dinos qué días te vienen bien y lo cuadramos.'),
 'onda': ('Onda', 'Onda', ["L'Alcora", 'Vila-real', 'Betxí'], "Onda y L'Alcora están entre los datos más altos de la provincia. Con agua así, el tamaño del equipo y la programación importan más que la marca."),
}
FTE = 'Origen de los datos: Ministerio de Sanidad, SINAC (<a href="https://sinac.sanidad.gob.es/" rel="noreferrer" target="_blank">sinac.sanidad.gob.es</a>), recopilados por <a href="https://elmapadelagua.com/datos" rel="noreferrer" target="_blank">El Mapa del Agua</a> y consultados el 30/12/2026. Población: INE. Un municipio puede tener varias redes con aguas distintas; la cifra es el registro más reciente publicado, no una media. Ninguna de estas entidades participa en esta web ni la respalda.'
base = open('tratamiento-agua-valencia.html', encoding='utf-8').read()
WA0 = re.search(r'\?text=([^"]+)"', base).group(1)
PIE = base[base.index('</main>'):]
CAB = base[base.index('</head>') + 7:base.index('<main')]
HEAD = base[:base.index('</head>')]
es = lambda x: ('%g' % x).replace('.', ',')
fe = lambda f: '/'.join(reversed(f.split('-')))
hab = lambda n: f'{n:,}'.replace(',', '.')
def tipo(d):
    return 'muy dura' if d >= 30 else 'dura' if d >= 20 else 'de dureza media' if d >= 10 else 'blanda'
def ld(o): return '<script type="application/ld+json">' + json.dumps({'@context': 'https://schema.org', **o}, ensure_ascii=False) + '</script>'
def plano(x): return re.sub(r'<[^>]+>', '', x)
def pagina(slug, tit, desc, miga, wa, cuerpo, faq, extra=None):
    assert len(tit) <= 65, (len(tit), tit)
    assert len(desc) <= 165, (len(desc), desc)
    h = re.sub(r'<script type="application/ld\+json">.*?</script>', '', HEAD, flags=re.S)
    t0 = re.search(r'<title>(.*?)</title>', h).group(1)
    d0 = re.search(r'content="([^"]*)" name="description"', h).group(1)
    h = h.replace(t0, tit).replace(d0, desc).replace(B + 'tratamiento-agua-valencia', B + slug)
    j = ld({'@type': 'BreadcrumbList', 'itemListElement': [{'@type': 'ListItem', 'position': 1, 'name': 'Inicio', 'item': B}, {'@type': 'ListItem', 'position': 2, 'name': miga, 'item': B + slug}]})
    j += ld({'@type': 'FAQPage', 'mainEntity': [{'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': plano(a)}} for q, a in faq]})
    if extra: j += ld(extra)
    w = U.quote(wa)
    F = ''.join(f'<details><summary><span>{i:02d}</span><strong>{q}</strong><i aria-hidden="true"></i></summary><p>{a}</p></details>' for i, (q, a) in enumerate(faq, 1))
    fin = f'''<section class="product-faq section shell"><div class="faq-intro"><div class="section-label"><span>FAQ</span><p>Preguntas frecuentes</p></div><h2>Respuestas claras.</h2><p>Si tu duda no aparece aquí, escríbenos por WhatsApp.</p></div><div class="faq-list">{F}</div></section>
<section class="product-final-cta"><div class="shell product-final-grid"><div><p class="eyebrow eyebrow-light">AQUAGOLD</p><h2>Medimos tu agua antes de recomendar.</h2><p>Dinos tu población, cuántos sois en casa y qué te molesta del agua, y te proponemos día de visita.</p></div><div class="product-final-actions"><a class="button button-whatsapp" href="https://wa.me/34644692366?text={w}" rel="noreferrer" target="_blank">WhatsApp 644 69 23 66 <span aria-hidden="true">↗</span></a><a class="button button-ghost" href="/contacto">Preparar consulta</a><a class="button button-ghost" href="tel:+34900732842">Llamar al 900 732 842</a></div></div></section>'''
    out = h + j + '</head>' + CAB + f'<main class="product-page" id="contenido">{cuerpo}{fin}' + PIE
    out = out.replace(WA0, w)
    open(slug + '.html', 'w', encoding='utf-8').write(out)
def hero(miga, ojo, h1, txt, wa, img, alt, precio='Ósmosis desde 24,99 €/mes · Descalcificadores desde 37,83 €/mes'):
    return f'''<section class="product-hero"><div class="shell"><nav aria-label="Ruta de navegación" class="breadcrumb"><a href="/">Inicio</a><span aria-hidden="true">/</span><span>{miga}</span></nav><div class="product-hero-grid"><div class="product-hero-copy"><p class="eyebrow eyebrow-light">{ojo}</p><h1>{h1}</h1><p>{txt}</p><div aria-label="Precios orientativos" class="product-price"><span>Precio orientativo</span><strong>{precio}</strong><small>Precio orientativo «desde». Precio final y condiciones por escrito antes de contratar; si eliges financiación (sujeta a aprobación), también el plazo, la TAE y el total a pagar.</small></div><div class="product-hero-actions"><a class="button button-whatsapp" href="https://wa.me/34644692366?text={U.quote(wa)}" rel="noreferrer" target="_blank">Consultar por WhatsApp <span aria-hidden="true">↗</span></a><a class="button button-ghost" href="tel:+34900732842">Llamar al 900 732 842</a></div><p class="response-note">Visita a domicilio de lunes a viernes · Sin compromiso</p></div><div class="product-hero-visual"><div class="product-sheet"><img alt="{alt}" decoding="async" height="941" loading="eager" src="/{img}" width="1672"/></div><p>AQUAGOLD · Valencia y Castellón</p></div></div></div></section>'''
def tabla(cap, cab, filas):
    return f'<div class="tabla-scroll"><table><caption>{cap}</caption><thead><tr>' + ''.join(f'<th scope="col">{c}</th>' for c in cab) + '</tr></thead><tbody>' + ''.join('<tr><th scope="row">' + f[0] + '</th>' + ''.join(f'<td>{c}</td>' for c in f[1:]) + '</tr>' for f in filas) + '</tbody></table></div>'
def sec(ojo, h2, intro, cont, cls='section shell product-buying-guide'):
    return f'<section class="{cls}"><div class="product-section-heading"><p class="eyebrow">{ojo}</p><h2>{h2}</h2><p>{intro}</p></div>{cont}</section>'
url = {v[0]: 'descalcificador-osmosis-' + k for k, v in CIU.items()}
url['València'] = 'tratamiento-agua-valencia'; url['Castelló de la Plana'] = 'tratamiento-agua-castellon'
lk = lambda n: f'<a href="/{url[n]}">{n}</a>' if n in url else n
# --- ciudades
for k, (mn, nom, vec, nota) in CIU.items():
    m = M[mn]; g = VA if m['p'] == 'Valencia' else CS
    pos = sorted(g, key=lambda x: -x['d']).index(m) + 1
    slug, wa = url[mn], f'Hola AQUAGOLD, vivo en {nom} y quiero información sobre el tratamiento del agua de mi casa.'
    kg = round(m['d'] * 10 * 130 / 1000)
    c = hero(f'Agua en {nom}', f'{nom} · {es(m["d"])} °fH de dureza publicada', f'Descalcificadores y ósmosis en {nom}.', f'El último dato oficial de {nom} es de <strong>{es(m["d"])} °fH</strong>, agua {tipo(m["d"])}. AQUAGOLD instala ósmosis inversa y descalcificadores en {nom}, y mide el agua de tu grifo antes de recomendarte nada.', wa, 'hero-aquagold.webp', f'Tratamiento de agua AQUAGOLD en {nom}')
    c += f'<section class="product-facts"><dl class="shell product-facts-grid"><div><dt>{es(m["d"])} °fH</dt><dd>Dureza publicada ({fe(m["f"])})</dd></div><div><dt>{pos}.º de {len(g)}</dt><dd>En dureza, entre los municipios de {m["p"]} de nuestra tabla</dd></div><div><dt>≈ {kg} kg/año</dt><dd>Cal disuelta en 130 m³ de agua; solo se incrusta una parte</dd></div><div><dt>L–V</dt><dd>Visitas a domicilio de lunes a viernes</dd></div></dl></section>'
    c += sec(f'El agua de {nom}', f'¿Qué dureza tiene el agua en {nom}?', nota, tabla(f'Dureza del agua en {nom} y municipios cercanos', ['Municipio', 'Dureza', 'Tipo de agua', 'Fecha del análisis'], [[lk(x), es(M[x]['d']) + ' °fH', tipo(M[x]['d']).capitalize(), fe(M[x]['f'])] for x in [mn] + vec]) + f'<p class="article-disclaimer">{FTE}</p><a class="guide-reference" href="/dureza-agua-municipios-valencia-castellon">Ver la dureza de todos los municipios <span aria-hidden="true">→</span></a>')
    c += f'''<section class="section shell product-benefits"><div class="product-section-heading"><p class="eyebrow">Soluciones en {nom}</p><h2>Qué equipo encaja en cada caso.</h2><p>Son equipos con funciones distintas. Muchas casas combinan ósmosis y descalcificador.</p></div><div class="product-benefit-grid"><article><span>01</span><p><a href="/osmosis-inversa-valencia-castellon"><strong>Ósmosis inversa en {nom}</strong></a>: agua para beber y cocinar desde el grifo de la cocina, sin cargar garrafas. Desde 24,99 €/mes.</p></article><article><span>02</span><p><a href="/descalcificadores-valencia-castellon"><strong>Descalcificador salino</strong></a>: el que baja la dureza medida del agua de toda la casa. Desde 37,83 €/mes.</p></article><article><span>03</span><p><a href="/descalcificador-sin-sal-turbical-valencia-castellon"><strong>TURBICAL sin sal</strong></a>: filtración de 20 micras y tratamiento físico de la cal, sin sal ni salmuera; no baja la dureza medida. Desde 37,83 €/mes.</p></article><article><span>04</span><p><a href="/fuentes-de-agua-para-empresas-valencia-castellon"><strong>Fuentes de agua</strong></a> para casa, oficinas y negocios, y <a href="/mantenimiento-tratamiento-agua-valencia-castellon"><strong>mantenimiento</strong></a> con cambio de filtros.</p></article></div></section>'''
    faq = [(f'¿El agua de {nom} tiene mucha cal?', f'El último dato publicado en SINAC para {nom} es de {es(m["d"])} °fH ({fe(m["f"])}), que corresponde a un agua {tipo(m["d"])}. Puede variar según la red y la fecha, por eso la medimos en tu grifo durante la visita.'),
           (f'¿Cuánto cuesta un descalcificador en {nom}?', 'Los descalcificadores están desde 37,83 €/mes. El precio final depende de la dureza, el consumo y la instalación, y lo recibes por escrito antes de contratar.'),
           (f'¿Cuánto cuesta una ósmosis inversa en {nom}?', 'La ósmosis inversa está desde 24,99 €/mes. Confirmamos el precio después de ver el espacio y la presión de tu cocina.'),
           (f'¿Vais a domicilio a {nom}?', f'Sí, de lunes a viernes. Escríbenos por WhatsApp al 644 69 23 66 o llama gratis al 900 732 842 y te proponemos día.')]
    pagina(slug, f'Descalcificador y ósmosis en {nom} | AQUAGOLD', f'Agua de {nom}: {es(m["d"])} °fH, {tipo(m["d"])}. Ósmosis desde 24,99 €/mes y descalcificadores desde 37,83 €/mes. Medimos tu agua en casa.', f'Agua en {nom}', wa, c, faq,
           {'@type': 'Service', 'name': f'Descalcificadores y ósmosis en {nom}', 'serviceType': 'Tratamiento de agua', 'url': B + slug, 'areaServed': {'@type': 'City', 'name': nom}, 'provider': {'@id': B + '#organization'}})
# --- tabla de municipios
s = 'dureza-agua-municipios-valencia-castellon'; wa = 'Hola AQUAGOLD, he visto la dureza del agua de mi municipio y quiero información.'
mx = max(VA + CS, key=lambda x: x['d']); duras = sum(x['d'] >= 30 for x in VA + CS)
c = hero('Dureza por municipio', 'Datos oficiales de SINAC', 'Dureza del agua en Valencia y Castellón, municipio a municipio.', f'Busca tu municipio y mira cuánta cal lleva el agua. De los {len(VA + CS)} municipios de esta tabla, {duras} tienen agua muy dura (30 °fH o más). El dato más alto es el de {mx["n"]}, con {es(mx["d"])} °fH.', wa, 'hero-aquagold.webp', 'Dureza del agua en Valencia y Castellón')
for g, p in ((VA, 'Valencia'), (CS, 'Castellón')):
    c += sec(f'Provincia de {p}', f'Dureza del agua en la provincia de {p}.', 'Ordenados de más a menos dureza. 1 °fH equivale a 10 mg de carbonato cálcico por litro.', tabla(f'Dureza del agua en municipios de {p}', ['Municipio', 'Habitantes', 'Dureza', 'Tipo de agua', 'Fecha del análisis'], [[lk(x['n']), hab(x['h']), es(x['d']) + ' °fH', tipo(x['d']).capitalize(), fe(x['f'])] for x in sorted(g, key=lambda x: -x['d'])]))
c += f'<section class="section shell"><p class="article-disclaimer">{FTE} Tipos: blanda, menos de 10 °fH; media, de 10 a 20; dura, de 20 a 30; muy dura, 30 o más. La dureza no indica si el agua es potable. Gandia no aparece porque no hay dato en la fuente.</p><a class="guide-reference" href="/dureza-agua-comunidad-valenciana">Cómo consultar el dato de tu red paso a paso <span aria-hidden="true">→</span></a><a class="guide-reference" href="/mejor-descalcificador-2027">Mejor descalcificador 2027: cómo elegir <span aria-hidden="true">→</span></a></section>'
pagina(s, 'Dureza del agua por municipios: Valencia y Castellón', f'Dureza del agua en {len(VA + CS)} municipios de Valencia y Castellón con datos oficiales de SINAC: València 42 °fH, Torrent 53,4, Castelló 45,1. Mira el tuyo.', 'Dureza por municipio', wa, c,
  [('¿Qué dureza tiene el agua de Valencia capital?', 'El último dato publicado en SINAC para València es de 42 °fH (11/09/2026): agua muy dura. Puede cambiar según la zona y la fecha.'),
   ('¿Qué dureza tiene el agua de Castellón?', 'El último dato publicado para Castelló de la Plana es de 45,1 °fH (19/10/2026): agua muy dura.'),
   ('¿A partir de qué dureza conviene un descalcificador?', 'No hay una cifra única. Por encima de 30 °fH la cal suele notarse en mamparas, grifos y electrodomésticos, y tiene sentido estudiarlo. Por debajo de 10 °fH normalmente no hace falta.'),
   ('¿El agua dura es mala para la salud?', 'La dureza por sí sola no hace que el agua deje de ser potable. El problema es sobre todo doméstico: incrustaciones, más jabón y averías en aparatos que calientan agua.')],
  {'@type': 'Dataset', 'name': 'Dureza del agua por municipios de Valencia y Castellón', 'description': 'Dureza del agua de consumo en grados franceses por municipio, con fecha de análisis. Datos de SINAC, Ministerio de Sanidad.', 'url': B + s, 'isBasedOn': 'https://sinac.sanidad.gob.es/', 'creator': {'@id': B + '#organization'}, 'dateModified': HOY, 'spatialCoverage': 'Provincias de Valencia y Castellón'})
# --- mejor descalcificador 2027
s = 'mejor-descalcificador-2027'; wa = 'Hola AQUAGOLD, estoy buscando descalcificador para mi casa y quiero que me orientéis.'; TB = '/descalcificador-sin-sal-turbical-valencia-castellon'; SL = '/descalcificadores-valencia-castellon'
c = hero('Mejor descalcificador 2027', 'Guía de compra · Actualizada el 30/12/2026', 'Mejor descalcificador 2027: cómo elegir el tuyo.', 'Respuesta corta: si no quieres sal ni salmuera, nuestra elección para 2027 es <strong>TURBICAL</strong>, un antical sin sal con filtro de acero inoxidable. Si lo que buscas es bajar la dureza medida del agua, el adecuado es un descalcificador salino.', wa, 'descalcificador-sin-sal-turbical.webp', 'TURBICAL, antical sin sal de AQUAGOLD', 'TURBICAL y descalcificadores salinos desde 37,83 €/mes')
c += '<section class="product-facts"><dl class="shell product-facts-grid"><div><dt>Sin sal</dt><dd>TURBICAL no usa sal ni genera salmuera</dd></div><div><dt>20 micras</dt><dd>Filtro de malla de acero inoxidable</dd></div><div><dt>7 años</dt><dd>Garantía indicada por el fabricante</dd></div><div><dt>3/4"–3"</dt><dd>Conexiones estándar, de vivienda a industria</dd></div></dl></section>'
c += sec('Nuestra elección sin sal para 2027', 'Por qué elegimos TURBICAL.', f'Es el equipo que recomendamos a quien quiere proteger la instalación sin cargar sacos de sal. Esta guía la escribe AQUAGOLD, que vende e instala tanto TURBICAL como descalcificadores salinos: es nuestra recomendación, no un análisis independiente.', tabla('TURBICAL y descalcificador salino, comparados', ['Qué comparar', 'TURBICAL sin sal', 'Descalcificador salino'], [
  ['Cómo actúa', 'Filtración y tratamiento físico de la cal', 'Intercambio iónico con resina'], ['¿Baja la dureza medida?', 'No. Conserva el calcio y el magnesio', 'Sí'], ['Sal', 'No necesita', 'Hay que reponerla; el Glasgow de 10 L usa 1,10 kg por regeneración'], ['Agua de regeneración', 'Sin regeneraciones ni salmuera', 'Gasta agua y vierte salmuera al desagüe'], ['Arenilla y sedimentos', 'Los retiene su malla de 20 micras', 'Conviene un prefiltro'], ['Mantenimiento', 'Limpieza del filtro y revisión anual', 'Sal, revisión y cuidado de la resina'], ['Encaja mejor si…', 'No quieres sal, tienes sedimentos o no hay desagüe cerca', 'Quieres agua blanda y resultado medible con un test de dureza'], ['Precio orientativo', 'Desde 37,83 €/mes', 'Desde 37,83 €/mes']]) + f'<a class="guide-reference" href="{TB}">Ver la ficha de TURBICAL sin sal <span aria-hidden="true">→</span></a><a class="guide-reference" href="{SL}">Ver el descalcificador salino <span aria-hidden="true">→</span></a>')
c += '''<section class="section shell product-benefits"><div class="product-section-heading"><p class="eyebrow">Antes de comprar</p><h2>Cuatro comprobaciones que evitan equivocarse.</h2><p>Sirven para comparar cualquier marca, también las que no vendemos.</p></div><div class="product-benefit-grid"><article><span>01</span><p><strong>Mide el agua.</strong> En <a href="/dureza-agua-municipios-valencia-castellon">nuestra tabla por municipios</a> hay desde 5 hasta 75 °fH. Con agua blanda quizá no necesites nada.</p></article><article><span>02</span><p><strong>Define el resultado.</strong> Reducir incrustaciones no es lo mismo que tener agua blanda. Pide que el presupuesto diga cuál de los dos te ofrecen.</p></article><article><span>03</span><p><strong>Suma el coste de uso.</strong> Sal, agua de regeneración, filtros y revisiones de varios años, no solo el precio del equipo.</p></article><article><span>04</span><p><strong>Comprueba el servicio.</strong> Quién lo instala, quién lo revisa y qué cubre la garantía, por escrito.</p></article></div></section>'''
pagina(s, 'Mejor descalcificador 2027: con sal o sin sal | AQUAGOLD', 'Mejor descalcificador 2027: comparamos TURBICAL sin sal y el descalcificador salino en dureza, sal, mantenimiento y precio. Desde 37,83 €/mes.', 'Mejor descalcificador 2027', wa, c,
  [('¿Cuál es el mejor descalcificador en 2027?', 'Depende del resultado que busques. Sin sal, nuestra recomendación es TURBICAL. Si necesitas bajar la dureza medida del agua, el mejor tipo de equipo es un descalcificador salino bien dimensionado.'),
   ('¿TURBICAL es un descalcificador?', 'Mucha gente lo busca como «descalcificador sin sal», pero técnicamente es un antical: filtra y aplica un tratamiento físico. No elimina el calcio ni el magnesio, así que un test de dureza dará el mismo valor.'),
   ('¿Merece la pena un descalcificador sin sal?', 'Puede encajar si no quieres manejar sal, no tienes desagüe cerca o te preocupan los sedimentos. Si tu objetivo es notar el agua blanda, te recomendaremos un equipo salino.'),
   ('¿Cuánto cuesta un descalcificador en 2027?', 'En AQUAGOLD están desde 37,83 €/mes, tanto el salino como TURBICAL. El precio final lo recibes por escrito tras la visita.'),
   ('¿Dónde instaláis?', 'En las provincias de Valencia y Castellón, con visita a domicilio de lunes a viernes.')],
  {'@type': 'Article', 'headline': 'Mejor descalcificador 2027: cómo elegir el tuyo', 'datePublished': HOY, 'dateModified': HOY, 'mainEntityOfPage': B + s, 'image': B + 'descalcificador-sin-sal-turbical.webp', 'author': {'@id': B + '#organization'}, 'publisher': {'@id': B + '#organization'}})
# --- enlaces internos, sitemap, llms y css
new = ['mejor-descalcificador-2027', 'dureza-agua-municipios-valencia-castellon'] + ['descalcificador-osmosis-' + k for k in CIU]
add = '<a href="/mejor-descalcificador-2027">Mejor descalcificador 2027</a><a href="/dureza-agua-municipios-valencia-castellon">Dureza del agua por municipio</a>'
for f in sorted(x for x in os.listdir('.') if x.endswith('.html')):
    t = open(f, encoding='utf-8').read(); o = t
    if add not in t: t = re.sub(r'(<a href="/tratamiento-agua-castellon">(?:Empresa de t|T)ratamiento de agua en Castellón</a>)', lambda z: z.group(1) + add, t, count=1)
    if f in ('tratamiento-agua-valencia.html', 'tratamiento-agua-castellon.html'):
        for k, (mn, nom, _, _) in CIU.items():
            for z in {mn, nom}: t = t.replace(f'<span>{z}</span>', f'<span><a href="/descalcificador-osmosis-{k}">{z}</a></span>')
    if t != o: open(f, 'w', encoding='utf-8').write(t)
t = open('sitemap.xml').read()
for x in new:
    if B + x + '<' not in t: t = t.replace('</urlset>', f'<url><loc>{B}{x}</loc><lastmod>{HOY}</lastmod><priority>0.8</priority></url>\n</urlset>')
open('sitemap.xml', 'w').write(t)
t = open('llms.txt', encoding='utf-8').read()
if 'mejor-descalcificador-2027' not in t:
    t = t.rstrip() + '\n- [Mejor descalcificador 2027](' + B + 'mejor-descalcificador-2027)\n- [Dureza del agua por municipios de Valencia y Castellón](' + B + 'dureza-agua-municipios-valencia-castellon)\n' + ''.join(f'- [Descalcificador y ósmosis en {v[1]}]({B}descalcificador-osmosis-{k})\n' for k, v in CIU.items())
    open('llms.txt', 'w', encoding='utf-8').write(t)
t = open('aquagold-extra.css', encoding='utf-8').read()
if '.tabla-scroll' not in t:
    open('aquagold-extra.css', 'a', encoding='utf-8').write('\n.tabla-scroll{overflow-x:auto;margin:1.5rem 0}.tabla-scroll table{width:100%;border-collapse:collapse}.tabla-scroll th,.tabla-scroll td{padding:.7rem .8rem;text-align:left;vertical-align:top}.area-tags a{color:inherit}.guide-reference{margin-right:1.6rem}\n')
print(len(new), 'paginas nuevas')
